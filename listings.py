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

_SAMPLE_LISTINGS = [
    (
        "COMP 2633 Textbook",
        "Textbooks",
        "Foundations of Software Engineering. Light highlighting, pickup on campus.",
        45.0,
        "Riddell Library",
        "demo",
        "demo@mtroyal.ca",
        "available",
    ),
    (
        "Calculus tutoring",
        "Tutoring",
        "First-year calculus help on weekday evenings. One hour sessions.",
        25.0,
        "EB Building",
        "demo",
        "demo@mtroyal.ca",
        "available",
    ),
    (
        "Ride downtown Friday 5pm",
        "Rides",
        "Leaving Lincoln Park campus Friday at 5. Two seats.",
        8.0,
        "Main Entrance",
        "demo",
        "demo@mtroyal.ca",
        "available",
    ),
    (
        "Mini fridge",
        "Items",
        "Works well. Must pick up this week.",
        60.0,
        "Residence",
        "demo",
        "demo@mtroyal.ca",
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


def get_listings(category=None, status=None, query=None, owner=None, max_price=None):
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
        cursor = conn.execute(
            f"SELECT * FROM listings {where} ORDER BY id DESC",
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


def render():
    """Draw the Listings page."""
    import streamlit as st

    notice = st.session_state.pop("listings_notice", None)
    if notice:
        st.success(notice)

    st.title("Listings")
    st.caption("Post and browse what MRU students are offering right now.")

    signed_in = _current_user()
    if signed_in:
        st.caption(f"Signed in as {signed_in}")

    browse, post, mine = st.tabs(["Browse", "Post a listing", "My listings"])

    with browse:
        _render_browse()
    with post:
        _render_post(signed_in)
    with mine:
        _render_mine(signed_in)


_CARD_CSS = """
<style>
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_"]) {
  display: flex !important;
  flex-wrap: wrap !important;
  gap: 16px !important;
  justify-content: flex-start !important;
  align-items: flex-start !important;
}
[data-testid="stHorizontalBlock"]:has([class*="st-key-card_"]) > div {
  width: 250px !important;
  flex: 0 0 250px !important;
  min-width: 250px !important;
}
[class*="st-key-card_"] {
  position: relative;
  width: 250px;
  height: 250px;
}
.sq-card {
  width: 250px;
  height: 250px;
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
  padding: 0.9rem 0.9rem 3rem;
  border-radius: 16px;
  border: 1px solid #4A90E2;
  background: #1a2d4d;
  color: #f0f4ff;
  overflow: hidden;
}
.sq-top, .sq-foot {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  font-size: 0.72rem;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  opacity: 0.85;
}
.sq-title {
  font-size: 1.15rem;
  font-weight: 700;
  line-height: 1.25;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.sq-blurb {
  font-size: 0.85rem;
  line-height: 1.3;
  opacity: 0.85;
  display: -webkit-box;
  -webkit-line-clamp: 3;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.sq-price {
  margin-top: auto;
  font-size: 1.35rem;
  font-weight: 700;
  color: #7eb6ff;
}
[class*="st-key-card_"] [data-testid="stButton"] {
  position: absolute;
  left: 0.9rem;
  right: 0.9rem;
  bottom: 0.75rem;
  z-index: 2;
}
</style>
"""


def _card_markup(listing):
    status = listing["status"] if listing["status"] in STATUSES else "closed"
    return f"""
    <div class="sq-card">
      <div class="sq-top">
        <span>{html.escape(listing["category"])}</span>
        <span class="sq-status">{html.escape(status)}</span>
      </div>
      <div class="sq-title">{html.escape(listing["title"])}</div>
      <div class="sq-blurb">{html.escape(listing["description"] or "No description.")}</div>
      <div class="sq-price">{html.escape(_money(listing["price"]))}</div>
      <div class="sq-foot">
        <span>{html.escape(listing["location"] or "Campus")}</span>
        <span>{html.escape(listing["owner"])}</span>
      </div>
    </div>
    """


def _render_browse():
    import streamlit as st

    if st.session_state.pop("listings_clear_filters", False):
        st.session_state["listing_search"] = ""
        st.session_state["listing_category"] = "All"
        st.session_state["listing_status"] = "All"
        st.session_state["listing_max_price"] = 0.0

    filters = st.columns([2, 1, 1, 1])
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
            "Max price (0 = any)",
            min_value=0.0,
            value=0.0,
            step=5.0,
            key="listing_max_price",
        )

    listings = get_listings(
        category=category,
        status=status,
        query=query,
        max_price=max_price,
    )
    st.write(f"{len(listings)} listing{'s' if len(listings) != 1 else ''}")

    if not listings:
        st.info("No listings match those filters.")
        return

    selected_id = st.session_state.get("selected_listing_id")
    selected = next((item for item in listings if item["id"] == selected_id), None)

    st.markdown(_CARD_CSS, unsafe_allow_html=True)
    row = st.columns(len(listings), gap="small")
    for column, listing in zip(row, listings):
        with column:
            with st.container(key=f"card_{listing['id']}"):
                st.markdown(_card_markup(listing), unsafe_allow_html=True)
                if st.button(
                    "Details",
                    key=f"details_{listing['id']}",
                    use_container_width=True,
                ):
                    st.session_state["selected_listing_id"] = listing["id"]
                    st.rerun()

    if selected:
        st.divider()
        st.subheader(selected["title"])
        st.write(selected["description"] or "No description.")
        detail = st.columns(4)
        detail[0].metric("Price", _money(selected["price"]))
        detail[1].metric("Status", selected["status"])
        detail[2].metric("Location", selected["location"] or "—")
        detail[3].metric("Category", selected["category"])
        st.caption(f"Contact: {selected['contact'] or 'Not provided'}")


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
            st.text_input("Your name", value=signed_in, disabled=True)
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
