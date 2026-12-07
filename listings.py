"""Listings for MRU Student Now.

main.py calls render() when the Listings page is selected.
booking.py can use get_listings(), get_listing(), and set_listing_status().
If database.py defines get_connection(), connect(), or get_db(), listings are
stored with that connection. Otherwise they are stored in listings.db.
If accounts.py signs someone in, put their name in st.session_state["user"].
"""

import html
import os
import sqlite3
from datetime import datetime

import streamlit as st

CATEGORIES = [
    "Textbooks",
    "Tutoring",
    "Rides",
    "Items",
    "Events",
    "Services",
    "Housing",
    "Other",
]
CATEGORY_ICON = {
    "Textbooks": "📚",
    "Tutoring": "✏️",
    "Rides": "🚗",
    "Items": "📦",
    "Events": "🎟️",
    "Services": "🛠️",
    "Housing": "🏠",
    "Other": "✨",
}

# Sample students used by the seeded listings. messages.py replies once
# so the inbox works before a second real account exists.
DEMO_SELLERS = {
    "Maya Chen": {
        "program": "Software Engineering",
        "reply": "Hey! Yes, {title} is still available. I can meet at Riddell Library after 3.",
    },
    "Jordan Hale": {
        "program": "General Science",
        "reply": "Hi — {title} is still open. Weekday evenings in EB work best for me.",
    },
    "Priya Nair": {
        "program": "Nursing",
        "reply": "Hey! I still have room for {title}. Main Entrance, I will be in a grey Civic.",
    },
    "Leo Okonkwo": {
        "program": "Computer Science",
        "reply": "Yep, {title} is still up. I am in East Residence if you want to swing by.",
    },
    "Sofia Alvarez": {
        "program": "Education",
        "reply": "Hi! {title} is still happening. Message me what time you are free.",
    },
    "Ethan Brooks": {
        "program": "Business",
        "reply": "Thanks for asking — {title} is still available. Bissett lobby is an easy meetup.",
    },
    "Aisha Rahman": {
        "program": "Psychology",
        "reply": "Hello! {title} is still available. I can show you around Residence tomorrow.",
    },
    "Noah Kim": {
        "program": "Chemistry",
        "reply": "Hi! {title} is still available. I am on campus between classes most days.",
    },
}
STATUSES = ["available", "booked", "closed"]
LOCATIONS = [
    "Riddell Library",
    "Wyckham House",
    "EB Building",
    "Bissett School of Business",
    "Recreation",
    "Residence",
    "Main Entrance",
    "Off campus",
    "Other",
]

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "listings.db")

# Inserted oldest-first. Browse shows newest first, so the last rows land on top.
_SAMPLE_LISTINGS = [
    (
        "Winter jacket, size M",
        "Items",
        "Navy, worn one season. Small mark on the cuff. Pickup at Wyckham.",
        35.0,
        "Wyckham House",
        "Noah Kim",
        "noah.kim@mtroyal.ca",
        "available",
    ),
    (
        "CHEM 1201 notes pack",
        "Textbooks",
        "Printed lecture notes and last year's midterm with my workings. No textbook included.",
        10.0,
        "EB Building",
        "Noah Kim",
        "noah.kim@mtroyal.ca",
        "available",
    ),
    (
        "Desk lamp",
        "Items",
        "Already claimed by my roommate. Leaving the post up so nobody makes the trip.",
        12.0,
        "Residence",
        "Aisha Rahman",
        "aisha.rahman@mtroyal.ca",
        "closed",
    ),
    (
        "January sublet, East Residence",
        "Housing",
        "Single room for January only. Furnished, 4-month meal plan not included. Quiet floor.",
        680.0,
        "Residence",
        "Aisha Rahman",
        "aisha.rahman@mtroyal.ca",
        "available",
    ),
    (
        "Intro stats tutoring",
        "Tutoring",
        "MGMT and first-year stats. One hour, bring the problem set. Evenings after 5.",
        30.0,
        "Bissett School of Business",
        "Ethan Brooks",
        "ethan.brooks@mtroyal.ca",
        "available",
    ),
    (
        "Resume review, 30 minutes",
        "Services",
        "Co-op student in Bissett. I will mark up a PDF and talk through it once.",
        15.0,
        "Bissett School of Business",
        "Ethan Brooks",
        "ethan.brooks@mtroyal.ca",
        "available",
    ),
    (
        "TI-84 Plus",
        "Other",
        "Works, cover included. I am done with the courses that need it.",
        45.0,
        "Bissett School of Business",
        "Ethan Brooks",
        "ethan.brooks@mtroyal.ca",
        "available",
    ),
    (
        "Moving boxes, free",
        "Items",
        "Six intact boxes from move-in. First person to message can take all of them.",
        0.0,
        "Residence",
        "Sofia Alvarez",
        "sofia.alvarez@mtroyal.ca",
        "available",
    ),
    (
        "Open mic, Thursday guest list",
        "Events",
        "Wyckham stage, 7pm. I have two extra spots on the list. No cover if you are with me.",
        0.0,
        "Wyckham House",
        "Sofia Alvarez",
        "sofia.alvarez@mtroyal.ca",
        "available",
    ),
    (
        "COMP 1701 study group",
        "Events",
        "Sunday 2–4 in EB 2050. Bring the assignment. Not tutoring, just working through it together.",
        0.0,
        "EB Building",
        "Leo Okonkwo",
        "leo.okonkwo@mtroyal.ca",
        "available",
    ),
    (
        "Mini fridge",
        "Items",
        "Works, cleaned out. You need a car or a friend with one. This week only.",
        55.0,
        "Residence",
        "Leo Okonkwo",
        "leo.okonkwo@mtroyal.ca",
        "available",
    ),
    (
        "Airport Sunday, 6am",
        "Rides",
        "One seat left to YYC. I am leaving from the Main Entrance at 6. Split gas.",
        15.0,
        "Main Entrance",
        "Priya Nair",
        "priya.nair@mtroyal.ca",
        "booked",
    ),
    (
        "Ride downtown Friday 5pm",
        "Rides",
        "Leaving Lincoln Park at 5, dropping along 17th Ave. Two seats. Cash or e-transfer.",
        6.0,
        "Main Entrance",
        "Priya Nair",
        "priya.nair@mtroyal.ca",
        "available",
    ),
    (
        "Commuter bike",
        "Items",
        "Hybrid, lock included. Tune-up last month. I am switching to transit for winter.",
        140.0,
        "Recreation",
        "Jordan Hale",
        "jordan.hale@mtroyal.ca",
        "available",
    ),
    (
        "Calculus evening session",
        "Tutoring",
        "First-year calculus, one hour. Bring the questions you are stuck on. EB study rooms.",
        20.0,
        "EB Building",
        "Jordan Hale",
        "jordan.hale@mtroyal.ca",
        "available",
    ),
    (
        "Python help before midterms",
        "Tutoring",
        "COMP labs and first-year Python. One hour at a library table. I will not write the assignment.",
        25.0,
        "Riddell Library",
        "Maya Chen",
        "maya.chen@mtroyal.ca",
        "available",
    ),
    (
        "COMP 2633 textbook",
        "Textbooks",
        "Foundations of Software Engineering. Light highlighting in chapter 2, otherwise clean. Pickup at Riddell.",
        40.0,
        "Riddell Library",
        "Maya Chen",
        "maya.chen@mtroyal.ca",
        "available",
    ),
]


class ListingError(ValueError):
    """Raised when a listing cannot be saved."""


def _connection():
    """Return (connection, owned). Owned connections are closed by the caller."""
    try:
        import database
    except Exception:
        database = None

    if database is not None:
        for name in ("get_connection", "connect", "get_db"):
            opener = getattr(database, name, None)
            if callable(opener):
                return opener(), False

    return sqlite3.connect(DB_PATH), True


def _ensure_schema(conn, seed):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            price REAL NOT NULL DEFAULT 0,
            location TEXT NOT NULL DEFAULT '',
            owner TEXT NOT NULL DEFAULT '',
            contact TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'available',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    if not seed:
        return
    count = conn.execute("SELECT COUNT(*) FROM listings").fetchone()[0]
    if count:
        return
    now = _now()
    conn.executemany(
        """
        INSERT INTO listings (
            title, category, description, price, location,
            owner, contact, status, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [row + (now, now) for row in _SAMPLE_LISTINGS],
    )


def _with_db(work, seed=None):
    conn, owned = _connection()
    if seed is None:
        seed = owned
    try:
        _ensure_schema(conn, seed)
        result = work(conn)
        conn.commit()
        return result
    finally:
        if owned:
            conn.close()


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def _clean_text(value, field, required=False):
    text = "" if value is None else str(value).strip()
    if required and not text:
        raise ListingError(f"{field} is required.")
    return text


def _validate(data, partial=False):
    cleaned = {}
    if not partial or "title" in data:
        cleaned["title"] = _clean_text(data.get("title"), "Title", required=True)
    if not partial or "category" in data:
        category = _clean_text(data.get("category"), "Category", required=True)
        if category not in CATEGORIES:
            raise ListingError("Choose a category from the list.")
        cleaned["category"] = category
    if not partial or "description" in data:
        cleaned["description"] = _clean_text(data.get("description"), "Description")
    if not partial or "price" in data:
        try:
            price = float(data.get("price", 0) or 0)
        except (TypeError, ValueError):
            raise ListingError("Price must be a number.")
        if price < 0:
            raise ListingError("Price cannot be negative.")
        cleaned["price"] = round(price, 2)
    if not partial or "location" in data:
        cleaned["location"] = _clean_text(data.get("location"), "Location")
    if not partial or "owner" in data:
        cleaned["owner"] = _clean_text(data.get("owner"), "Name", required=True)
    if not partial or "contact" in data:
        cleaned["contact"] = _clean_text(data.get("contact"), "Contact")
    if not partial or "status" in data:
        status = _clean_text(data.get("status", "available"), "Status", required=True).lower()
        if status not in STATUSES:
            raise ListingError("Status must be available, booked, or closed.")
        cleaned["status"] = status
    return cleaned


def _rows(cursor):
    columns = [item[0] for item in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def get_listings(category=None, status=None, query=None, owner=None, max_price=None, sort=None):
    """Return listings, newest first. Empty filters are ignored."""

    def work(conn):
        clauses = []
        params = []
        if category and category != "All":
            clauses.append("category = ?")
            params.append(category)
        if status and status != "All":
            clauses.append("status = ?")
            params.append(status)
        if owner:
            clauses.append("LOWER(owner) = LOWER(?)")
            params.append(owner.strip())
        if max_price not in (None, "", 0, 0.0):
            clauses.append("price <= ?")
            params.append(float(max_price))
        if query and query.strip():
            like = f"%{query.strip()}%"
            clauses.append(
                "(title LIKE ? OR description LIKE ? OR location LIKE ? OR owner LIKE ?)"
            )
            params.extend([like, like, like, like])
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        order = {
            "price_asc": "ORDER BY price ASC, id DESC",
            "price_desc": "ORDER BY price DESC, id DESC",
        }.get(sort, "ORDER BY id DESC")
        cursor = conn.execute(
            f"SELECT * FROM listings {where} {order}",
            params,
        )
        return _rows(cursor)

    return _with_db(work)


def get_listing(listing_id):
    """Return one listing, or None."""

    def work(conn):
        cursor = conn.execute("SELECT * FROM listings WHERE id = ?", (int(listing_id),))
        rows = _rows(cursor)
        return rows[0] if rows else None

    return _with_db(work)


def create_listing(data):
    """Save a listing and return its id."""
    cleaned = _validate(data)
    now = _now()

    def work(conn):
        cursor = conn.execute(
            """
            INSERT INTO listings (
                title, category, description, price, location,
                owner, contact, status, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cleaned["title"],
                cleaned["category"],
                cleaned["description"],
                cleaned["price"],
                cleaned["location"],
                cleaned["owner"],
                cleaned["contact"],
                cleaned["status"],
                now,
                now,
            ),
        )
        return cursor.lastrowid

    return _with_db(work)


def update_listing(listing_id, data):
    """Update fields on an existing listing. Returns False if it does not exist."""
    if get_listing(listing_id) is None:
        return False
    cleaned = _validate(data, partial=True)
    if not cleaned:
        return True
    cleaned["updated_at"] = _now()
    assignments = ", ".join(f"{column} = ?" for column in cleaned)
    values = list(cleaned.values()) + [int(listing_id)]

    def work(conn):
        conn.execute(f"UPDATE listings SET {assignments} WHERE id = ?", values)
        return True

    return _with_db(work)


def delete_listing(listing_id):
    """Delete a listing. Returns False if it does not exist."""

    def work(conn):
        cursor = conn.execute("DELETE FROM listings WHERE id = ?", (int(listing_id),))
        return cursor.rowcount > 0

    return _with_db(work)


def set_listing_status(listing_id, status):
    """Set available, booked, or closed. Used by booking.py."""
    return update_listing(listing_id, {"status": status})


def _current_user():
    try:
        import streamlit as st
    except Exception:
        return None
    user = st.session_state.get("user")
    if user is None:
        user = st.session_state.get("username") or st.session_state.get("current_user")
    if isinstance(user, dict):
        for key in ("username", "name", "email"):
            value = user.get(key)
            if value:
                return str(value).strip()
        return None
    if isinstance(user, str) and user.strip():
        return user.strip()
    return None


def _money(price):
    if float(price) == 0:
        return "Free"
    return f"${float(price):.2f}"


def _signed_in_user():
    try:
        import accounts
    except Exception:
        return None
    return accounts.current_session_user()


def _owns(listing, signed_in):
    owner = (listing.get("owner") or "").strip().lower()
    if not owner or not signed_in:
        return False
    names = {signed_in.strip().lower()}
    user = _signed_in_user()
    if user and user.get("name"):
        names.add(user["name"].strip().lower())
    return owner in names


def _message_listing(listing, signed_in):
    import messages
    import streamlit as st

    if not signed_in:
        st.session_state["switch_to"] = "Account"
        st.rerun()
    if _owns(listing, signed_in):
        st.toast("This is your listing.")
        return
    try:
        messages.begin_chat(
            signed_in,
            listing.get("owner") or "",
            listing["id"],
            listing["title"],
        )
    except messages.MessageError as exc:
        st.error(str(exc))
        return
    st.session_state["switch_to"] = "Messages"
    st.rerun()


def render():
    """Draw the Listings page."""
    import streamlit as st

    notice = st.session_state.pop("listings_notice", None)
    if notice:
        st.success(notice)

    st.title("Marketplace")
    st.caption("Textbooks, rides, tutoring, and everything else MRU students are offering right now.")

    signed_in = _current_user()
    user = _signed_in_user()
    if user:
        import accounts

        st.markdown(
            f'<div style="margin-bottom:0.6rem;">Signed in as {accounts.person_html(user, 28)}</div>',
            unsafe_allow_html=True,
        )

    browse, post, mine = st.tabs(["Browse", "Post a listing", "My listings"])

    with browse:
        _render_browse(signed_in)
    with post:
        _render_post(signed_in)
    with mine:
        _render_mine(signed_in)


_CARD_CSS = """
<style>
.card-kicker {
  font-size: 0.75rem;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  opacity: 0.75;
  margin: 0.35rem 0 0;
}
.card-title {
  font-size: 1.05rem;
  font-weight: 700;
  line-height: 1.3;
  margin: 0.15rem 0 0.35rem;
}
.card-blurb {
  opacity: 0.88;
  font-size: 0.9rem;
  line-height: 1.35;
  min-height: 3.6em;
  margin: 0 0 0.4rem;
}
.card-price {
  color: #8EBAFF;
  font-weight: 700;
  font-size: 1.2rem;
  margin: 0;
}
</style>
"""

_STATUS_COLOR = {
    "available": "green",
    "booked": "orange",
    "closed": "gray",
}


def _blurb(text, limit=140):
    clean = " ".join((text or "No description.").split())
    if len(clean) <= limit:
        return clean
    return clean[: limit - 1].rstrip() + "…"


@st.dialog("Listing", width="large")
def _open_listing(listing, signed_in):
    import accounts

    st.markdown(accounts.person_html(listing.get("owner"), 56, show_program=True), unsafe_allow_html=True)
    icon = CATEGORY_ICON.get(listing["category"], "")
    st.markdown(f"## {icon} {listing['title']}")
    st.write(listing["description"] or "No description.")

    detail = st.columns(4)
    detail[0].metric("Price", _money(listing["price"]))
    detail[1].metric("Status", listing["status"])
    detail[2].metric("Location", listing["location"] or "—")
    detail[3].metric("Category", listing["category"])
    st.caption(f"Posted {listing['created_at']}")
    if listing.get("contact"):
        st.caption(f"Contact: {listing['contact']}")
    if listing["category"] == "Tutoring" and listing["status"] == "available":
        st.info("Open tutoring times show up under Scheduling & Booking once the tutor adds them.")

    if _owns(listing, signed_in):
        st.caption("This is your listing. Manage it under My listings.")
        return
    label = "Sign in to message" if not signed_in else "Message"
    if st.button(label, type="primary", use_container_width=True, icon=":material/chat:"):
        _message_listing(listing, signed_in)


def _render_card(listing, signed_in):
    import accounts
    import streamlit as st

    status = listing["status"] if listing["status"] in STATUSES else "closed"
    with st.container(border=True):
        st.markdown(
            accounts.person_html(listing.get("owner"), 40, show_program=True),
            unsafe_allow_html=True,
        )
        st.markdown(
            f'<p class="card-kicker">{html.escape(listing["category"])} · {html.escape(listing["location"] or "Campus")}</p>'
            f'<p class="card-title">{html.escape(CATEGORY_ICON.get(listing["category"], ""))} {html.escape(listing["title"])}</p>'
            f'<p class="card-blurb">{html.escape(_blurb(listing["description"]))}</p>'
            f'<p class="card-price">{html.escape(_money(listing["price"]))}</p>',
            unsafe_allow_html=True,
        )
        st.badge(status, color=_STATUS_COLOR.get(status, "gray"))
        view, msg = st.columns(2)
        with view:
            if st.button("View", key=f"view_{listing['id']}", use_container_width=True):
                _open_listing(listing, signed_in)
        with msg:
            if st.button("Message", key=f"msg_{listing['id']}", use_container_width=True):
                _message_listing(listing, signed_in)


def _render_browse(signed_in):
    import streamlit as st

    if st.session_state.pop("listings_clear_filters", False):
        st.session_state["listing_search"] = ""
        st.session_state["listing_category"] = "All"
        st.session_state["listing_status"] = "All"
        st.session_state["listing_max_price"] = 0.0
        st.session_state["listing_sort"] = "Newest"

    everything = get_listings()
    free = sum(1 for item in everything if float(item["price"]) == 0)
    stats = st.columns(3)
    stats[0].metric("Listings", len(everything))
    stats[1].metric("Categories", len({item["category"] for item in everything}))
    stats[2].metric("Free", free)

    filters = st.columns([2, 1, 1, 1, 1])
    with filters[0]:
        query = st.text_input(
            "Search", placeholder="Textbook, tutoring, ride...", key="listing_search"
        )
    with filters[1]:
        category = st.selectbox("Category", ["All"] + CATEGORIES, key="listing_category")
    with filters[2]:
        status = st.selectbox("Status", ["All"] + STATUSES, key="listing_status")
    with filters[3]:
        max_price = st.number_input(
            "Max price",
            min_value=0.0,
            step=5.0,
            help="0 means any price.",
            key="listing_max_price",
        )
    with filters[4]:
        sort_label = st.selectbox(
            "Sort",
            ["Newest", "Price: low", "Price: high"],
            key="listing_sort",
        )

    sort = {"Price: low": "price_asc", "Price: high": "price_desc"}.get(sort_label)
    listings = get_listings(
        category=category,
        status=status,
        query=query,
        max_price=max_price,
        sort=sort,
    )
    st.write(f"{len(listings)} listing{'s' if len(listings) != 1 else ''}")

    if not listings:
        st.info("No listings match those filters.")
        return

    st.markdown(_CARD_CSS, unsafe_allow_html=True)
    for start in range(0, len(listings), 3):
        row = st.columns(3, gap="medium")
        for column, listing in zip(row, listings[start : start + 3]):
            with column:
                _render_card(listing, signed_in)


def _render_post(signed_in):
    import streamlit as st

    with st.form("create_listing", clear_on_submit=True):
        title = st.text_input("Title")
        category = st.selectbox("Category", CATEGORIES)
        description = st.text_area("Description")
        price_col, location_col = st.columns(2)
        with price_col:
            price = st.number_input("Price ($)", min_value=0.0, value=0.0, step=1.0)
        with location_col:
            location = st.selectbox("Location", LOCATIONS)
        if signed_in:
            user = _signed_in_user()
            shown = user["name"] if user and user.get("name") else signed_in
            st.text_input("Your name", value=shown, disabled=True)
            owner = signed_in
        else:
            owner = st.text_input("Your name")
        contact = st.text_input("Contact", placeholder="Email or phone")
        submitted = st.form_submit_button("Post listing")

    if not submitted:
        return
    try:
        listing_id = create_listing(
            {
                "title": title,
                "category": category,
                "description": description,
                "price": price,
                "location": location,
                "owner": owner,
                "contact": contact,
                "status": "available",
            }
        )
    except ListingError as exc:
        st.error(str(exc))
        return
    st.session_state["listings_notice"] = f"Listing #{listing_id} posted."
    st.session_state["selected_listing_id"] = listing_id
    st.session_state["listings_clear_filters"] = True
    st.rerun()


def _render_mine(signed_in):
    import streamlit as st

    if signed_in:
        owner = signed_in
        st.caption(f"Showing listings posted by {owner}.")
    else:
        owner = st.text_input("Find listings by name", key="my_listings_owner")
        if not owner.strip():
            st.info("Enter the name you used when posting, or sign in.")
            return

    mine = get_listings(owner=owner)
    if not mine:
        st.info("You have no listings yet.")
        return

    labels = {f"#{item['id']} · {item['title']}": item for item in mine}
    choice = st.selectbox("Your listing", list(labels))
    listing = labels[choice]

    with st.form(f"edit_listing_{listing['id']}"):
        title = st.text_input("Title", value=listing["title"])
        category = st.selectbox(
            "Category",
            CATEGORIES,
            index=CATEGORIES.index(listing["category"])
            if listing["category"] in CATEGORIES
            else 0,
        )
        description = st.text_area("Description", value=listing["description"])
        price = st.number_input("Price ($)", min_value=0.0, value=float(listing["price"]), step=1.0)
        location_index = LOCATIONS.index(listing["location"]) if listing["location"] in LOCATIONS else 0
        location = st.selectbox("Location", LOCATIONS, index=location_index)
        contact = st.text_input("Contact", value=listing["contact"])
        status = st.selectbox(
            "Status",
            STATUSES,
            index=STATUSES.index(listing["status"]) if listing["status"] in STATUSES else 0,
        )
        confirm_delete = st.checkbox("Delete this listing")
        save = st.form_submit_button("Save changes")

    if not save:
        return
    if confirm_delete:
        delete_listing(listing["id"])
        if st.session_state.get("selected_listing_id") == listing["id"]:
            st.session_state["selected_listing_id"] = None
        st.session_state["listings_notice"] = "Listing deleted."
        st.rerun()
    try:
        update_listing(
            listing["id"],
            {
                "title": title,
                "category": category,
                "description": description,
                "price": price,
                "location": location,
                "contact": contact,
                "status": status,
            },
        )
    except ListingError as exc:
        st.error(str(exc))
        return
    st.session_state["listings_notice"] = "Listing updated."
    st.rerun()


if __name__ == "__main__":
    import streamlit as st

    st.set_page_config(page_title="MRU Student Now", layout="wide")
    render()
