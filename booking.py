"""Scheduling & Booking page for MRU Student Now (phase 1).

mainDash.py calls render(st.session_state.user).

- Tutors (role Instructor or Both) add time slots to their Tutoring listings.
- Any signed-in user can book an open slot and cancel their bookings.
- Storage and booking rules live in database.py.
"""

from datetime import time, timedelta

import streamlit as st

import database as db
import listings

TUTOR_ROLES = ("Instructor", "Both")
SAME_AS_LISTING = "Same as listing"


def render(user=None):
    """Draw the Scheduling & Booking page."""
    db.init_db()

    st.title("Scheduling & Booking")
    st.caption(
        "Book a tutoring session with another MRU student, "
        "or post your own times."
    )

    notice = st.session_state.pop("booking_notice", None)

    if notice:
        st.success(notice)

    user = _user_info(user)

    # Allow guest access
    if user is None:
        import uuid

        if "guest_id" not in st.session_state:
            st.session_state.guest_id = "guest_" + uuid.uuid4().hex

        user = {
            "username": st.session_state.guest_id,
            "name": "Guest",
            "email": "",
            "role": "Student"
        }

    is_tutor = user["role"] in TUTOR_ROLES

    names = ["Find a session", "My bookings"]

    if is_tutor:
        names.append("My availability")

    tabs = st.tabs(names)

    with tabs[0]:
        _render_find(user)

    with tabs[1]:
        _render_my_bookings(user)

    if is_tutor:
        with tabs[2]:
            _render_availability(user)
    if user is None:
    if "guest_id" not in st.session_state:
        import uuid
        st.session_state.guest_id = "guest_" + uuid.uuid4().hex

    user = {
        "username": st.session_state.guest_id,
        "name": "Guest",
        "email": "",
        "role": "Student"
    }

    is_tutor = user["role"] in TUTOR_ROLES
    names = ["Find a session", "My bookings"]
    if is_tutor:
        names.append("My availability")
    tabs = st.tabs(names)

    with tabs[0]:
        _render_find(user)
    with tabs[1]:
        _render_my_bookings(user)
    if is_tutor:
        with tabs[2]:
            _render_availability(user)


# -----------------------------------
# Helpers
# -----------------------------------

def _user_info(user):
    """Normalise the user dict from accounts.py, or None if signed out."""
    if not isinstance(user, dict) or not user.get("username"):
        return None
    return {
        "username": user["username"],
        "name": user.get("name") or user["username"],
        "email": user.get("email") or "",
        "role": user.get("role") or "Student",
    }


def _money(price):
    price = float(price or 0)
    return "Free" if price == 0 else f"${price:.2f}"


def _sync_listing(listing_id):
    """Mark a tutoring listing booked when every upcoming slot is taken."""
    listing = listings.get_listing(listing_id)
    if not listing or listing["status"] == "closed":
        return
    open_count, booked_count = db.slot_counts(listing_id)
    status = "booked" if booked_count and not open_count else "available"
    if status != listing["status"]:
        try:
            listings.set_listing_status(listing_id, status)
        except listings.ListingError:
            pass


def _finish(message):
    st.session_state["booking_notice"] = message
    st.rerun()


# -----------------------------------
# Dialogs
# -----------------------------------

@st.dialog("Confirm booking")
def _confirm_booking(slot, user):
    st.markdown(f"**{slot['listing_title']}** with {slot['tutor_name']}")
    st.write(f"{db.pretty_date(slot['slot_date'], long=True)} · {db.pretty_range(slot)}")
    st.write(f"📍 {slot['location'] or 'Location TBD'} · {_money(slot.get('price'))}")

    note = st.text_area(
        "Note for your tutor (optional)",
        placeholder="What do you want to work on?",
        max_chars=500,
    )

    if st.button("Confirm booking", type="primary", use_container_width=True):
        try:
            db.book_slot(slot["id"], user["username"], user["name"], user["email"], note)
        except db.BookingError as exc:
            st.error(str(exc))
            return
        _sync_listing(slot["listing_id"])
        _finish(
            f"Booked {slot['listing_title']} on "
            f"{db.pretty_date(slot['slot_date'])} at {db.pretty_time(slot['start_time'])}."
        )


@st.dialog("Cancel session")
def _confirm_cancel(row, user, as_tutor):
    st.markdown(f"**{row['listing_title']}**")
    st.write(f"{db.pretty_date(row['slot_date'], long=True)} · {db.pretty_range(row)}")
    if as_tutor:
        st.warning(f"{row['student_name']}'s booking will be cancelled and this time removed.")
    else:
        st.write("This time will open up for other students.")

    keep, cancel = st.columns(2)
    if keep.button("Keep it", use_container_width=True):
        st.rerun()
    if cancel.button("Cancel session", type="primary", use_container_width=True):
        try:
            listing_id = db.cancel_booking(row["booking_id"], user["username"])
        except db.BookingError as exc:
            st.error(str(exc))
            return
        _sync_listing(listing_id)
        _finish("Session cancelled.")


# -----------------------------------
# Find a session
# -----------------------------------

def _render_find(user):
    slots = db.get_open_slots(exclude_username=user["username"] if user else None)

    # Attach live listing info and hide slots whose listing was closed or deleted.
    cache, shown = {}, []
    for slot in slots:
        lid = slot["listing_id"]
        if lid not in cache:
            cache[lid] = listings.get_listing(lid)
        listing = cache[lid]
        if not listing or listing["status"] == "closed":
            continue
        slot["listing_title"] = listing["title"]
        slot["price"] = listing["price"]
        shown.append(slot)

    if not shown:
        st.info("No open sessions right now. Check back soon.")
        return

    search_col, subject_col = st.columns([2, 1])
    query = search_col.text_input(
        "Search", placeholder="Calculus, tutor name, location...", key="booking_search"
    )
    subjects = ["All"] + sorted({slot["listing_title"] for slot in shown})
    subject = subject_col.selectbox("Subject", subjects, key="booking_subject")

    if subject != "All":
        shown = [s for s in shown if s["listing_title"] == subject]
    if query.strip():
        needle = query.strip().lower()
        shown = [
            s for s in shown
            if needle in s["listing_title"].lower()
            or needle in s["tutor_name"].lower()
            or needle in s["location"].lower()
        ]

    st.write(f"{len(shown)} open session{'s' if len(shown) != 1 else ''}")
    if not shown:
        st.info("No sessions match that search.")
        return

    current_day = None
    for slot in shown:
        if slot["slot_date"] != current_day:
            current_day = slot["slot_date"]
            st.subheader(db.pretty_date(current_day, long=True))

        with st.container(border=True):
            info, action = st.columns([4, 1], vertical_alignment="center")
            info.markdown(f"**{slot['listing_title']}** with {slot['tutor_name']}")
            info.caption(
                f"{db.pretty_range(slot)} · {slot['location'] or 'Location TBD'} · "
                f"{_money(slot['price'])}"
            )
            with action:
                clicked = st.button(
                    "Book",
                    key=f"book_{slot['id']}",
                    type="primary",
                    use_container_width=True,
)
            if clicked:
                _confirm_booking(slot, user)


# -----------------------------------
# My bookings (student side)
# -----------------------------------

def _render_my_bookings(user):
    rows = db.get_student_bookings(user["username"])
    upcoming = [r for r in rows if r["status"] == "confirmed" and db.is_upcoming(r)]
    history = [r for r in rows if r not in upcoming]

    st.subheader("Upcoming")
    if not upcoming:
        st.info("No upcoming sessions. Book one in **Find a session**.")

    for row in upcoming:
        with st.container(border=True):
            info, action = st.columns([4, 1], vertical_alignment="center")
            info.markdown(f"**{row['listing_title']}** with {row['tutor_name']}")
            info.caption(
                f"{db.pretty_date(row['slot_date'])} · {db.pretty_range(row)} · "
                f"{row['location'] or 'Location TBD'}"
            )
            if row["note"]:
                info.caption(f"Your note: {row['note']}")
            with action:
                clicked = st.button(
                    "Cancel", key=f"cancel_student_{row['id']}", use_container_width=True
                )
            if clicked:
                _confirm_cancel({**row, "booking_id": row["id"]}, user, as_tutor=False)

    if history:
        with st.expander(f"Past and cancelled ({len(history)})"):
            for row in reversed(history):
                if row["status"] == "cancelled":
                    label = f"Cancelled by {row['cancelled_by'] or 'someone'}"
                else:
                    label = "Done"
                st.write(
                    f"{db.pretty_date(row['slot_date'])} · {db.pretty_range(row)} · "
                    f"**{row['listing_title']}** with {row['tutor_name']} — {label}"
                )


# -----------------------------------
# My availability (tutor side)
# -----------------------------------

def _render_availability(user):
    mine = [
        listing
        for listing in listings.get_listings(owner=user["username"], category="Tutoring")
        if listing["status"] != "closed"
    ]
    if not mine:
        st.info(
            "Post a **Tutoring** listing on the **Browse Listings** page first, "
            "then come back here to add times."
        )
        return

    st.subheader("Add availability")
    by_label = {f"{item['title']} (#{item['id']})": item for item in mine}
    today = db.now_local().date()

    with st.form("add_slots"):
        label = st.selectbox("Tutoring listing", list(by_label))

        day_col, start_col, end_col = st.columns(3)
        day = day_col.date_input(
            "Date", value=today, min_value=today, max_value=today + timedelta(days=180)
        )
        start = start_col.time_input("Start", value=time(16, 0), step=timedelta(minutes=15))
        end = end_col.time_input("End", value=time(17, 0), step=timedelta(minutes=15))

        location_col, repeat_col = st.columns(2)
        location = location_col.selectbox("Location", [SAME_AS_LISTING] + listings.LOCATIONS)
        repeat = repeat_col.number_input(
            "Repeat weekly for (weeks)", min_value=1, max_value=db.MAX_REPEAT_WEEKS, value=1
        )
        submitted = st.form_submit_button("Add availability", type="primary")

    if submitted:
        listing = by_label[label]
        where = listing["location"] if location == SAME_AS_LISTING else location
        try:
            ids = db.create_slots(
                listing["id"], listing["title"], user["username"], user["name"],
                day, start, end, where, repeat,
            )
        except db.BookingError as exc:
            st.error(str(exc))
        else:
            _sync_listing(listing["id"])
            _finish(f"Added {len(ids)} time slot{'s' if len(ids) != 1 else ''}.")

    st.subheader("Your upcoming times")
    slots = db.get_tutor_slots(user["username"])
    if not slots:
        st.caption("No upcoming times yet.")
        return

    for slot in slots:
        with st.container(border=True):
            info, action = st.columns([4, 1], vertical_alignment="center")
            info.markdown(
                f"**{db.pretty_date(slot['slot_date'])} · {db.pretty_range(slot)}** — "
                f"{slot['listing_title']}"
            )
            if slot["status"] == "open":
                info.caption(f"Open · {slot['location'] or 'Location TBD'}")
                with action:
                    if st.button("Remove", key=f"remove_{slot['id']}", use_container_width=True):
                        try:
                            listing_id = db.remove_slot(slot["id"], user["username"])
                        except db.BookingError as exc:
                            st.error(str(exc))
                        else:
                            _sync_listing(listing_id)
                            _finish("Time slot removed.")
            else:
                contact = f" · {slot['student_email']}" if slot["student_email"] else ""
                info.caption(f"Booked by {slot['student_name']}{contact}")
                if slot["note"]:
                    info.caption(f"Note: {slot['note']}")
                with action:
                    clicked = st.button(
                        "Cancel", key=f"cancel_tutor_{slot['id']}", use_container_width=True
                    )
                if clicked:
                    _confirm_cancel(slot, user, as_tutor=True)
