"""Direct messages for MRU Student Now.

Threads are tied to a listing. mainDash.py calls render() for the Messages
page. listings.py calls begin_chat() when someone hits Message on a listing.

Sample students in listings.DEMO_SELLERS reply once, so the inbox is usable
before two real accounts exist. Real students see the thread when they sign
in on this same app.
"""

import html
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st

from db_config import MESSAGES_DB as DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL DEFAULT 0,
    listing_title TEXT NOT NULL DEFAULT '',
    user_lo TEXT NOT NULL,
    user_hi TEXT NOT NULL,
    lo_label TEXT NOT NULL,
    hi_label TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(listing_id, user_lo, user_hi)
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT
);

CREATE INDEX IF NOT EXISTS messages_by_conversation
    ON messages(conversation_id, id);
"""


class MessageError(ValueError):
    """Raised when a message cannot be sent. The text is safe to show."""


def _stamp():
    try:
        import database as booking_db

        return booking_db.now_local().strftime("%Y-%m-%d %H:%M")
    except Exception:
        return datetime.now().strftime("%Y-%m-%d %H:%M")


def _key(value):
    return (value or "").strip().lower()


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def _demo_reply(label, listing_title):
    try:
        import listings
    except Exception:
        return None
    wanted = _key(label)
    for name, info in getattr(listings, "DEMO_SELLERS", {}).items():
        if _key(name) == wanted:
            reply = info.get("reply") or ""
            return reply.replace("{title}", listing_title or "this")
    return None


def begin_chat(sender, recipient, listing_id, listing_title):
    """Open (or create) a thread and stash a draft greeting."""
    conv_id = get_or_create(sender, recipient, listing_id, listing_title)
    title = (listing_title or "this listing").strip()
    st.session_state["active_conversation"] = conv_id
    st.session_state["message_prefill"] = f'Hi! Is "{title}" still available?'
    return conv_id


def get_or_create(sender, recipient, listing_id=0, listing_title=""):
    me, them = (sender or "").strip(), (recipient or "").strip()
    me_key, them_key = _key(me), _key(them)
    if not me_key or not them_key:
        raise MessageError("Choose someone to message.")
    if me_key == them_key:
        raise MessageError("You can't message yourself.")

    pair = sorted([(me_key, me), (them_key, them)])
    lo_key, lo_label = pair[0]
    hi_key, hi_label = pair[1]
    listing_id = int(listing_id or 0)
    title = (listing_title or "").strip()
    now = _stamp()

    init_db()
    with _connect() as conn:
        existing = conn.execute(
            """
            SELECT id FROM conversations
            WHERE listing_id = ? AND user_lo = ? AND user_hi = ?
            """,
            (listing_id, lo_key, hi_key),
        ).fetchone()
        if existing:
            return existing["id"]
        try:
            cursor = conn.execute(
                """
                INSERT INTO conversations (
                    listing_id, listing_title, user_lo, user_hi,
                    lo_label, hi_label, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (listing_id, title, lo_key, hi_key, lo_label, hi_label, now, now),
            )
        except sqlite3.IntegrityError:
            existing = conn.execute(
                """
                SELECT id FROM conversations
                WHERE listing_id = ? AND user_lo = ? AND user_hi = ?
                """,
                (listing_id, lo_key, hi_key),
            ).fetchone()
            return existing["id"]
        return cursor.lastrowid


def send_message(conversation_id, sender, body):
    text = (body or "").strip()
    if not text:
        raise MessageError("Write a message first.")
    text = text[:1000]
    sender_key = _key(sender)
    if not sender_key:
        raise MessageError("Sign in to send a message.")

    now = _stamp()
    init_db()
    with _connect() as conn:
        conv = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (int(conversation_id),),
        ).fetchone()
        if conv is None:
            raise MessageError("That conversation is gone.")
        if sender_key not in (conv["user_lo"], conv["user_hi"]):
            raise MessageError("You are not part of this conversation.")

        conn.execute(
            """
            INSERT INTO messages (conversation_id, sender, body, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (conv["id"], sender_key, text, now),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv["id"]),
        )

        other_key = conv["user_hi"] if sender_key == conv["user_lo"] else conv["user_lo"]
        other_label = conv["hi_label"] if other_key == conv["user_hi"] else conv["lo_label"]
        already = conn.execute(
            """
            SELECT 1 FROM messages
            WHERE conversation_id = ? AND sender = ?
            LIMIT 1
            """,
            (conv["id"], other_key),
        ).fetchone()
        import accounts
        reply = None if already or accounts.get_public_profile(other_key) else _demo_reply(other_label, conv["listing_title"])
        if reply:
            conn.execute(
                """
                INSERT INTO messages (conversation_id, sender, body, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (conv["id"], other_key, reply, now),
            )

    return True


def _as_dicts(rows):
    return [dict(row) for row in rows]


def list_conversations(username):
    me = _key(username)
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT c.*,
                (
                    SELECT COUNT(*) FROM messages m
                    WHERE m.conversation_id = c.id
                      AND m.sender != ?
                      AND m.read_at IS NULL
                ) AS unread,
                (
                    SELECT body FROM messages m2
                    WHERE m2.conversation_id = c.id
                    ORDER BY m2.id DESC LIMIT 1
                ) AS preview
            FROM conversations c
            WHERE c.user_lo = ? OR c.user_hi = ?
            ORDER BY c.updated_at DESC, c.id DESC
            """,
            (me, me, me),
        ).fetchall()
    return _as_dicts(rows)


def get_messages(conversation_id):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (int(conversation_id),),
        ).fetchall()
    return _as_dicts(rows)


def mark_read(conversation_id, username):
    me = _key(username)
    init_db()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE messages
            SET read_at = ?
            WHERE conversation_id = ? AND sender != ? AND read_at IS NULL
              AND EXISTS (SELECT 1 FROM conversations c WHERE c.id=messages.conversation_id AND (c.user_lo=? OR c.user_hi=?))
            """,
            (_stamp(), int(conversation_id), me, me, me),
        )


def unread_count(username):
    me = _key(username)
    if not me:
        return 0
    init_db()
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS n
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.sender != ?
              AND m.read_at IS NULL
              AND (c.user_lo = ? OR c.user_hi = ?)
            """,
            (me, me, me),
        ).fetchone()
    return int(row["n"] if row else 0)


def _other(conv, me):
    if conv["user_lo"] == _key(me):
        return conv["user_hi"], conv["hi_label"]
    return conv["user_lo"], conv["lo_label"]


def _bubble(mine, body, when, context=''):
    background = '#28639A' if mine else '#1B3553'
    alignment = 'flex-end' if mine else 'flex-start'
    quote = (f'<div style="border-left:3px solid #8CBCE9;background:#142B45;'
             f'padding:8px;margin-bottom:8px;border-radius:3px;font-size:.85rem">'
             f'<small>Replying to listing</small><br>{html.escape(context)}</div>') if context else ''
    return (f'<div style="display:flex;justify-content:{alignment};margin:9px 0">'
            f'<div style="max-width:82%;min-width:90px;background:{background};'
            'border:1px solid #45678B;border-radius:6px;padding:10px 14px;color:#F0F4FF;overflow-wrap:anywhere">'
            f'{quote}<div style="white-space:pre-wrap">{html.escape(body)}</div>'
            f'<div style="text-align:right;font-size:.72rem;opacity:.72;margin-top:6px">{html.escape(when)}</div></div></div>')


def _listing_card(conv, item):
    title = (item or {}).get('title') or conv['listing_title'] or 'Listing'
    detail = 'Listing no longer available' if not item else (
        f"{item['category']} · ${float(item['price']):.2f} · {item['location']} · {item['status'].title()}")
    description = (item or {}).get('description','')[:180]
    return (f'<div style="background:#203D60;border:1px solid #52769B;border-radius:5px;padding:14px;margin:10px 0;color:#F0F4FF">'
            f'<small>MARKETPLACE LISTING</small><div style="font-size:1.15rem;font-weight:700">{html.escape(title)}</div>'
            f'<div>{html.escape(detail)}</div><small>{html.escape(description)}</small></div>')


def _offer_card(offer, user):
    import appointment_payments as pay
    import database as db
    me = _key(user['username'])
    with st.container(border=True):
        st.caption('APPOINTMENT OFFER · SIMULATED PAYMENT')
        st.text(offer['title'])
        st.write(f"{db.pretty_date(offer['slot_date'], long=True)} · {db.pretty_range(offer)}")
        st.text(offer['location'] or 'Location TBD')
        st.write(f"**{pay.money(offer['amount'])}**")
        status = offer['status']
        if status == 'paid':
            if offer['booking_status'] == 'cancelled':
                st.warning('Booking cancelled. Demo payment history retained.')
            else:
              st.markdown("""
              <div style="
                    background:#123B2C;
                    border:1px solid #39C27A;
                    color:#E8FFF2;
                    padding:12px 14px;
                    border-radius:6px;
                    font-weight:600;
                    margin:6px 0 8px 0;">
                    ✅ Payment confirmed · Appointment added to both schedules
                </div>
                """, unsafe_allow_html=True)
            st.caption(f"Method: {offer['method']}")
        elif status == 'declined':
            st.caption('Offer declined or withdrawn.')
        elif offer['slot_status'] != 'open' or not db.is_upcoming(offer):
            st.warning('This time is no longer available.')
        elif me == offer['student']:
            w = pay.wallet(me)
            methods = ['One-time demo card', 'Credits']
            if w['saved_card']:
                methods.insert(0,'Saved demo card')
            if not offer['amount']:
                methods.insert(0,'Free session')
            st.caption(f"Demo credits available: {pay.money(w['credits'])}. No real charge or card entry.")
            method = st.selectbox('Payment method',methods,key=f"method_{offer['id']}")
            a,b = st.columns(2)
            try:
                if a.button('Confirm demo payment',key=f"pay_{offer['id']}",type='primary',use_container_width=True):
                    pay.pay_offer(offer['id'],user,method)
                    st.rerun()
                if b.button('Decline',key=f"decline_{offer['id']}"):
                    pay.decline_offer(offer['id'],user)
                    st.rerun()
            except db.BookingError as exc:
                st.error(str(exc))
        else:
            st.info('Awaiting student payment. Time is not reserved yet.')
            if st.button('Withdraw offer',key=f"withdraw_{offer['id']}"):
                try:
                    pay.decline_offer(offer['id'],user)
                    st.rerun()
                except db.BookingError as exc:
                    st.error(str(exc))

@st.fragment(run_every="3s")
def render():
    import accounts
    import listings
    import database as db
    import appointment_payments as pay

    st.title('Messages')
    st.caption('Discuss listings, arrange tutoring and confirm appointments.')
    user = accounts.current_session_user()
    if not user:
        st.info('Sign in to message other students.')
        if st.button('Go to My Account'):
            st.session_state['switch_to'] = 'Account'
            st.rerun()
        return
    me = user['username']
    st.session_state['viewing_messages'] = True
    pay.init_db()
    convos = list_conversations(me)
    active = st.session_state.get('active_conversation')
    if not any(c['id'] == active for c in convos):
        active = convos[0]['id'] if convos else None
    st.session_state['active_conversation'] = active
    if active:
        mark_read(active,me)
    st.markdown('''<style>
    [class*="st-key-msg_inbox_"] {background:#142849;border-radius:5px;padding:10px;}
    [class*="st-key-msg_inbox_selected_"] {background:#294D74;border:1px solid #729AC1;}
    .st-key-msg_composer {background:#142849;border-radius:5px;padding:12px;}
    .st-key-msg_history {border-radius:5px;}
    [class*="st-key-msg_inbox_"] button,.st-key-msg_composer button {border-radius:4px;}
    </style>''',unsafe_allow_html=True)
    inbox,thread = st.columns([1,2],gap='medium')
    with inbox:
        st.subheader('Inbox')
        if st.button('Refresh messages',key='msg_refresh',use_container_width=True):
            st.rerun()
        if not convos:
            st.info('Open a marketplace listing to start a conversation.')
            if st.button('Browse listings'):
                st.session_state['switch_to']='Browse'
                st.rerun()
        for c in convos:
            other, label = _other(c,me)
            selected = c['id']==active
            prefix = 'msg_inbox_selected_' if selected else 'msg_inbox_'
            with st.container(border=True,key=prefix+str(c['id'])):
                st.markdown(accounts.person_html(other if accounts.get_public_profile(other) else label,32),unsafe_allow_html=True)
                st.text(c['listing_title'] or 'Direct message')
                preview=(c['preview'] or 'No messages yet').replace('\n',' ')[:70]
                st.text(preview)
                if c['unread'] and not selected:
                    st.caption(f"{c['unread']} unread")
                if st.button('Current conversation' if selected else 'Open conversation',key=f"open_conv_{c['id']}",disabled=selected,use_container_width=True):
                    st.session_state['active_conversation']=c['id']
                    st.rerun()
    with thread:
        conv=next((c for c in convos if c['id']==active),None)
        if not conv:
            st.info('No conversation selected.')
            return
        other,label=_other(conv,me)
        person=accounts.get_public_profile(other)
        st.markdown(accounts.person_html(other if person else label,48,show_program=True),unsafe_allow_html=True)
        if not person:
            st.caption('Sample seller; register and link the account to enable real appointment offers.')
        item=listings.get_listing(conv['listing_id']) if conv['listing_id'] else None
        if conv['listing_id']:
            st.markdown(_listing_card(conv,item),unsafe_allow_html=True)
            if item and st.button('Browse marketplace',key='msg_view_listing'):
                st.session_state['selected_listing_id']=item['id']
                st.session_state['switch_to']='Browse'
                st.rerun()
        msgs=get_messages(active)
        offers=pay.offers_for(conv,me)
        events=[(m['created_at'],0,m['id'],m) for m in msgs]+[(o['created_at'],1,o['id'],o) for o in offers]
        with st.container(height=420,border=True,key='msg_history'):
            if not events:
                st.caption('Start the conversation below.')
            for _,kind,_,event in sorted(events,key=lambda e:e[:3]):
                if kind==0:
                    st.markdown(_bubble(event['sender']==_key(me),event['body'],event['created_at'],conv['listing_title']),unsafe_allow_html=True)
                else:
                    _offer_card(event,user)
        if user.get('role') in ('Instructor','Both') and item and item['category']=='Tutoring' and _key(item['owner'])==_key(me):
            with st.expander('Send an appointment offer'):
                slots=pay.eligible_slots(user,conv)
                if not slots:
                    st.info('Add an available time in Scheduling & Booking and make sure the recipient has a registered account.')
                else:
                    choices={s['id']:f"{db.pretty_date(s['slot_date'])} · {db.pretty_range(s)}" for s in slots}
                    slot_id=st.selectbox('Available time',list(choices),format_func=choices.get,key=f'offer_slot_{active}')
                    st.markdown(f"""
                    <div style="
                        background:#17304C;
                        border:1px solid #4F77A0;
                        border-radius:6px;
                        padding:10px 12px;
                        margin:8px 0;">
                        <div style="font-weight:700;color:#EAF2FF;">
                            Session price: ${float(item['price']):.2f}
                        </div>
                        <div style="font-size:0.9rem;color:#D2E4FA;">
                            The student will confirm the appointment with a simulated payment.
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    if st.button('Send appointment',key=f'offer_send_{active}',type='primary'):
                        try:
                            pay.create_offer(user,conv,slot_id)
                            st.rerun()
                        except db.BookingError as exc:
                            st.error(str(exc))
        draft=f'draft_{active}'
        if st.session_state.pop(f'clear_{active}',False):
            st.session_state[draft]=''
        prefill=st.session_state.pop('message_prefill',None)
        if prefill:
            st.session_state[draft]=prefill
        with st.container(border=True,key='msg_composer'):
            st.caption(f"Replying about {conv['listing_title']}" if conv['listing_title'] else 'Send a message')
            cols=st.columns(3)
            for i,template in enumerate(('Is this still available?','Can we meet on campus?','What condition is it in?')):
                if cols[i].button(template,key=f'tpl_{active}_{i}',use_container_width=True):
                    st.session_state['message_prefill']=template
                    st.rerun()
            body=st.text_area('Message',key=draft,placeholder='Write a message…',label_visibility='collapsed',height=90,max_chars=1000)
            if st.button('Send message',key=f'send_{active}',type='primary'):
                try:
                    send_message(active,me,body)
                    st.session_state[f'clear_{active}']=True
                    st.rerun()
                except MessageError as exc:
                    st.error(str(exc))
