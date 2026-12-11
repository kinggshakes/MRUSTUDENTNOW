"""Simulated appointment offers and payment preferences. No real payment data."""
import sqlite3
from decimal import Decimal, ROUND_HALF_UP
import streamlit as st
import accounts
import database as db
import listings


def key(value):
    return str(value or '').strip().lower()

def init_db():

    db.init_db()

    with db._db() as conn:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS appointment_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id INTEGER NOT NULL,
                slot_id INTEGER NOT NULL REFERENCES slots(id),
                tutor TEXT NOT NULL,
                student TEXT NOT NULL,
                title TEXT NOT NULL,
                amount INTEGER NOT NULL CHECK(amount >= 0),
                status TEXT NOT NULL DEFAULT 'pending',
                booking_id INTEGER REFERENCES bookings(id),
                method TEXT,
                created_at TEXT NOT NULL,
                paid_at TEXT
            );

            CREATE UNIQUE INDEX IF NOT EXISTS one_pending_offer
            ON appointment_offers(conversation_id, slot_id)
            WHERE status = 'pending';

            CREATE TABLE IF NOT EXISTS demo_wallets (
                username TEXT PRIMARY KEY,
                saved_card INTEGER NOT NULL DEFAULT 0,
                credits INTEGER NOT NULL DEFAULT 0
                    CHECK(credits >= 0)
            );
        """)

        # Initialize Maya's demo payment card
        conn.execute("""
            INSERT INTO demo_wallets (
                username, saved_card, credits
            )
            VALUES ('maya_chen', 1, 10000)
            ON CONFLICT(username) DO UPDATE SET
                saved_card = 1
        """)
def money(cents):
    return f'${cents / 100:.2f}'


def wallet(username):
    init_db()
    with db._db() as conn:
        row = conn.execute('SELECT * FROM demo_wallets WHERE username=?', (key(username),)).fetchone()
    return dict(row) if row else {'saved_card': 0, 'credits': 0}


def update_wallet(username, card=None, credits=0):
    init_db()
    with db._db(write=True) as conn:
        conn.execute('INSERT OR IGNORE INTO demo_wallets(username) VALUES (?)', (key(username),))
        if card is not None:
            conn.execute('UPDATE demo_wallets SET saved_card=? WHERE username=?', (int(card), key(username)))
        if credits:
            conn.execute('UPDATE demo_wallets SET credits=credits+? WHERE username=?', (credits, key(username)))


def eligible_slots(user, conv):
    if not user or user.get('role') not in ('Instructor', 'Both'):
        return []
    me = key(user['username'])
    if me not in (conv['user_lo'], conv['user_hi']):
        return []
    other = conv['user_hi'] if me == conv['user_lo'] else conv['user_lo']
    if not accounts.get_public_profile(other):
        return []
    item = listings.get_listing(conv['listing_id']) if conv['listing_id'] else None
    if not item or item['category'] != 'Tutoring' or item['status'] == 'closed' or key(item['owner']) != me:
        return []
    init_db()
    return [s for s in db.get_tutor_slots(me) if s['status'] == 'open' and s['listing_id'] == item['id']]


def create_offer(user, conv, slot_id):
    me = key(user['username'])
    profile = accounts.get_public_profile(me)
    if not profile or profile['role'] not in ('Instructor', 'Both'):
        raise db.BookingError('Only instructors can send appointment offers.')
    slot = next((s for s in eligible_slots(profile, conv) if s['id'] == slot_id), None)
    if not slot:
        raise db.BookingError('Select an available time on your own tutoring listing.')
    student = conv['user_hi'] if me == conv['user_lo'] else conv['user_lo']
    item = listings.get_listing(slot['listing_id'])
    amount = int((Decimal(str(item['price'])) * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    with db._db(write=True) as conn:
        live = conn.execute('SELECT * FROM slots WHERE id=?', (slot_id,)).fetchone()
        if not live or live['status'] != 'open' or not db.is_upcoming(live):
            raise db.BookingError('That time is no longer available.')
        try:
            conn.execute('''INSERT INTO appointment_offers
                (conversation_id,slot_id,tutor,student,title,amount,created_at)
                VALUES (?,?,?,?,?,?,?)''', (conv['id'],slot_id,me,student,item['title'],amount,db._stamp()))
        except sqlite3.IntegrityError as exc:
            raise db.BookingError('An offer for this time already exists in this chat.') from exc


def offers_for(conv, username):
    init_db()
    with db._db() as conn:
        rows = conn.execute('''SELECT o.*,s.slot_date,s.start_time,s.end_time,s.location,
            s.status AS slot_status,b.status AS booking_status
            FROM appointment_offers o JOIN slots s ON s.id=o.slot_id
            LEFT JOIN bookings b ON b.id=o.booking_id
            WHERE o.conversation_id=? AND (o.tutor=? OR o.student=?) ORDER BY o.id''',
            (conv['id'],key(username),key(username))).fetchall()
    return [dict(r) for r in rows]


def decline_offer(offer_id, user):
    me = key(user['username'])
    init_db()
    with db._db(write=True) as conn:
        changed = conn.execute("UPDATE appointment_offers SET status='declined' WHERE id=? AND status='pending' AND (student=? OR tutor=?)", (offer_id,me,me))
        if not changed.rowcount:
            raise db.BookingError('Offer is no longer pending.')


def pay_offer(offer_id, user, method):
    """Charge fake credits and book the slot in ONE SQLite transaction."""
    me = key(user['username'])
    init_db()
    with db._db(write=True) as conn:
        o = conn.execute('SELECT * FROM appointment_offers WHERE id=? AND student=?', (offer_id,me)).fetchone()
        if not o or o['status'] != 'pending':
            raise db.BookingError('This offer is not available to pay.')
        s = conn.execute('SELECT * FROM slots WHERE id=?', (o['slot_id'],)).fetchone()
        if not s or s['status'] != 'open' or not db.is_upcoming(s) or key(s['tutor_username']) != o['tutor']:
            raise db.BookingError('This appointment is no longer available.')
        item = listings.get_listing(s['listing_id'])
        if not item or item['status'] == 'closed' or key(item['owner']) != o['tutor'] or item['category'] != 'Tutoring':
            raise db.BookingError('The tutoring listing is no longer available.')
        tutor = accounts.get_public_profile(o['tutor'])
        if not tutor or tutor['role'] not in ('Instructor','Both'):
            raise db.BookingError('The tutor is no longer eligible.')
        # Check both participants against confirmed sessions in either role.
        for person in (me,o['tutor']):
            clash = conn.execute('''SELECT 1 FROM slots s JOIN bookings b ON b.slot_id=s.id
                WHERE b.status='confirmed' AND s.slot_date=? AND s.start_time<? AND ?<s.end_time
                AND (LOWER(b.student_username)=? OR LOWER(s.tutor_username)=?)''',
                (s['slot_date'],s['end_time'],s['start_time'],person,person)).fetchone()
            if clash:
                raise db.BookingError('One participant already has a session at that time.')
        conn.execute('INSERT OR IGNORE INTO demo_wallets(username) VALUES (?)',(me,))
        w = conn.execute('SELECT * FROM demo_wallets WHERE username=?',(me,)).fetchone()
        if method == 'Credits':
            if w['credits'] < o['amount']:
                raise db.BookingError('Not enough demo credits. Add credits in My Account.')
            conn.execute('UPDATE demo_wallets SET credits=credits-? WHERE username=?',(o['amount'],me))
        elif method == 'Saved demo card':
            if not w['saved_card']:
                raise db.BookingError('Add a demo card in My Account first.')
        elif method == 'One-time demo card':
            pass
        elif method == 'Free session' and o['amount'] == 0:
            pass
        else:
            raise db.BookingError('Choose a valid demo payment method.')
        conn.execute("UPDATE slots SET status='booked' WHERE id=?",(s['id'],))
        booking_id = conn.execute('''INSERT INTO bookings(slot_id,student_username,student_name,student_email,note,status,created_at)
            VALUES (?,?,?,?,?,'confirmed',?)''',(s['id'],user['username'],user.get('name') or me,user.get('email') or '', 'Accepted appointment offer (simulated payment)',db._stamp())).lastrowid
        conn.execute("UPDATE appointment_offers SET status='paid',booking_id=?,method=?,paid_at=? WHERE id=?",(booking_id,method,db._stamp(),offer_id))
    # The booking is already committed. Listing status is a secondary display update.
    try:
        opened, booked = db.slot_counts(s['listing_id'])
        listings.set_listing_status(s['listing_id'], 'booked' if booked and not opened else 'available')
    except (listings.ListingError, sqlite3.Error):
        pass
    return booking_id


def render_account(user):
    st.subheader("Payment details (demo)")
    st.caption("Simulation only. Do not enter real card numbers or banking information.")

    username = key(user["username"])
    w = wallet(username)

    if username == "maya_chen":
        st.success("Demo Visa •••• 4242 is attached to Maya's account and will always be approved for testing.")

    if w["saved_card"]:
        st.write("Saved card: Demo Visa •••• 4242")
    else:
        st.write("No demo card saved")

    col1, col2 = st.columns(2)
    with col1:
        if username != "maya_chen":
            if st.button(
                "Remove demo card" if w["saved_card"] else "Add demo card",
                key="demo_card_toggle"
            ):
                update_wallet(username, card=not w["saved_card"])
                st.rerun()

    with col2:
        if st.button("Add $50 demo credits", key="demo_add_credits"):
            update_wallet(username, credits=5000)
            st.rerun()

    st.metric("Demo credits", money(wallet(username)["credits"]))

    with db._db() as conn:
        rows = conn.execute(
            """
            SELECT title, amount, method, paid_at
            FROM appointment_offers
            WHERE student = ? AND status = 'paid'
            ORDER BY id DESC
            """,
            (username,)
        ).fetchall()

    st.markdown("**Simulated payment history**")
    if rows:
        for row in rows:
            st.write(f"{row['title']} · {money(row['amount'])} · {row['method']} · {row['paid_at']}")
    else:
        st.caption("No simulated payments yet.")
