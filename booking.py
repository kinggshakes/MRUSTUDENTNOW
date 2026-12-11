"""Calendar-based Scheduling & Booking page for MRU Student Now.

Replaces the old tabbed 'Find a session / My bookings / My availability' layout
with one integrated calendar view.

- Students see their confirmed tutoring appointments.
- Instructors see their open availability and booked sessions.
- Appointments paid through appointment_offers automatically appear here,
  because they are stored in bookings.db.
"""

from datetime import date, timedelta
import streamlit as st
from streamlit_calendar import calendar

import accounts
import database as db
import listings

TUTOR_ROLES = ("Instructor", "Both")


def render(user=None):
    db.init_db()

    st.title("Schedule")
    st.caption(
        "View your tutoring schedule in calendar form. "
        "Instructors can add availability, and paid appointments automatically appear here."
    )

    notice = st.session_state.pop("booking_notice", None)
    if notice:
        st.success(notice)

    user = _user_info(user)
    if user is None:
        st.info("Sign in on **My Account** to view your schedule.")
        return

    is_tutor = user["role"] in TUTOR_ROLES

    top_left, top_right = st.columns([3, 1], vertical_alignment="center")
    with top_left:
        st.markdown(
            f"#### {user['name']}'s Schedule"
        )
        role_label = "Instructor / Student" if is_tutor else "Student"
        st.caption(f"Role: {role_label}")
    with top_right:
        if is_tutor:
            if st.button("Add availability", type="primary", use_container_width=True):
                _add_availability_dialog(user)

    st.markdown(_legend_html(), unsafe_allow_html=True)

    events = _calendar_events(user)

    calendar_options = {
        "initialView": "timeGridWeek",
        "headerToolbar": {
            "left": "prev,next today",
            "center": "title",
            "right": "timeGridWeek,timeGridDay,dayGridMonth",
        },
        "slotMinTime": "08:00:00",
        "slotMaxTime": "22:00:00",
        "allDaySlot": False,
        "expandRows": True,
        "nowIndicator": True,
        "firstDay": 0,
        "height": 820,
        "eventTimeFormat": {
            "hour": "numeric",
            "minute": "2-digit",
            "meridiem": "short"
        },
    }

    custom_css = """
    .fc {
        background: transparent;
        color: #EAF2FF;
        border-radius: 8px;
    }
    .fc-theme-standard td,
    .fc-theme-standard th,
    .fc-theme-standard .fc-scrollgrid {
        border-color: #294766 !important;
    }
    .fc .fc-toolbar-title {
        color: #F2F7FF;
        font-size: 1.8rem !important;
        font-weight: 700;
    }
    .fc .fc-button {
        background: #345B84 !important;
        border: 1px solid #4F77A0 !important;
        color: white !important;
        border-radius: 6px !important;
        box-shadow: none !important;
    }
    .fc .fc-button:hover {
        background: #4472A3 !important;
    }
    .fc .fc-button-primary:not(:disabled).fc-button-active {
        background: #5A8FC7 !important;
        border-color: #7EA9D6 !important;
    }
    .fc .fc-col-header-cell-cushion,
    .fc .fc-timegrid-axis-cushion,
    .fc .fc-timegrid-slot-label-cushion {
        color: #D8E8FF !important;
        font-weight: 600;
    }
    .fc .fc-daygrid-day-number,
    .fc .fc-col-header-cell-cushion {
        text-decoration: none !important;
    }
    .fc .fc-timegrid-now-indicator-line {
        border-color: #FF4D4D !important;
        border-width: 2px !important;
    }
    .fc .fc-timegrid-now-indicator-arrow {
        border-top-color: #FF4D4D !important;
        border-bottom-color: #FF4D4D !important;
    }
    .fc .fc-day-today {
        background: rgba(111, 170, 232, 0.08) !important;
    }
    """

    state = calendar(
        events=events,
        options=calendar_options,
        custom_css=custom_css,
        key=f"schedule_calendar_{user['username']}"
    )

    event_click = None
    if isinstance(state, dict):
        event_click = state.get("eventClick")

    if event_click and event_click.get("event"):
        event = event_click["event"]
        props = event.get("extendedProps", {})
        _render_event_details(props, user)

    st.divider()
    st.subheader("Upcoming sessions")
    _render_upcoming_list(user)


def _user_info(user):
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


def _legend_html():
    return """
    <div style="display:flex;gap:10px;flex-wrap:wrap;margin:8px 0 18px 0;">
        <div style="background:#8EC5FF;color:#0F2740;padding:6px 10px;border-radius:6px;font-weight:600;">
            Open availability
        </div>
        <div style="background:#4D8FD1;color:white;padding:6px 10px;border-radius:6px;font-weight:600;">
            Your booked tutoring session
        </div>
        <div style="background:#4FB899;color:white;padding:6px 10px;border-radius:6px;font-weight:600;">
            Your confirmed booking
        </div>
    </div>
    """


def _calendar_events(user):
    events = []
    me = user["username"]
    is_tutor = user["role"] in TUTOR_ROLES

    # Tutor-side slots
    if is_tutor:
        for slot in db.get_tutor_slots(me):
            if slot["status"] == "cancelled":
                continue
            color = "#8EC5FF" if slot["status"] == "open" else "#4D8FD1"
            text = "#0F2740" if slot["status"] == "open" else "#FFFFFF"
            title = (
                f"{slot['listing_title']} · Open"
                if slot["status"] == "open"
                else f"{slot['listing_title']} · {slot.get('student_name') or 'Booked'}"
            )

            events.append({
                "id": f"slot_{slot['id']}",
                "title": title,
                "start": f"{slot['slot_date']}T{slot['start_time']}:00",
                "end": f"{slot['slot_date']}T{slot['end_time']}:00",
                "backgroundColor": color,
                "borderColor": color,
                "textColor": text,
                "extendedProps": {
                    "kind": "slot",
                    "slot_id": slot["id"],
                    "listing_id": slot["listing_id"],
                    "listing_title": slot["listing_title"],
                    "status": slot["status"],
                    "location": slot["location"],
                    "student_name": slot.get("student_name"),
                    "tutor_name": slot["tutor_name"],
                    "slot_date": slot["slot_date"],
                    "start_time": slot["start_time"],
                    "end_time": slot["end_time"],
                }
            })

    # Student-side confirmed bookings
    for booking in db.get_student_bookings(me):
        if booking["status"] != "confirmed":
            continue
        if not db.is_upcoming(booking):
            continue

        events.append({
            "id": f"booking_{booking['id']}",
            "title": f"{booking['listing_title']} · {booking['tutor_name']}",
            "start": f"{booking['slot_date']}T{booking['start_time']}:00",
            "end": f"{booking['slot_date']}T{booking['end_time']}:00",
            "backgroundColor": "#4FB899",
            "borderColor": "#4FB899",
            "textColor": "#FFFFFF",
            "extendedProps": {
                "kind": "booking",
                "booking_id": booking["id"],
                "listing_id": booking["listing_id"],
                "listing_title": booking["listing_title"],
                "location": booking["location"],
                "student_name": booking["student_name"],
                "tutor_name": booking["tutor_name"],
                "slot_date": booking["slot_date"],
                "start_time": booking["start_time"],
                "end_time": booking["end_time"],
                "note": booking.get("note", ""),
            }
        })

    return events


def _render_event_details(props, user):
    st.markdown("### Selected event")

    kind = props.get("kind")
    st.markdown(f"**{props.get('listing_title', 'Session')}**")
    st.caption(
        f"{db.pretty_date(props['slot_date'], long=True)} · "
        f"{db.pretty_time(props['start_time'])} – {db.pretty_time(props['end_time'])}"
    )
    st.write(f"📍 {props.get('location') or 'Location TBD'}")

    if kind == "slot":
        if props.get("status") == "open":
            st.info("This is open availability.")
            if st.button(
                "Remove availability",
                key=f"remove_slot_{props['slot_id']}",
                use_container_width=True
            ):
                try:
                    db.remove_slot(props["slot_id"], user["username"])
                    st.session_state["booking_notice"] = "Availability removed."
                    st.rerun()
                except db.BookingError as exc:
                    st.error(str(exc))
        else:
            st.success(
                f"Booked by {props.get('student_name') or 'a student'}."
            )

    elif kind == "booking":
        st.success(f"Tutor: {props.get('tutor_name')}")
        if props.get("note"):
            st.caption(f"Note: {props['note']}")


def _render_upcoming_list(user):
    me = user["username"]
    is_tutor = user["role"] in TUTOR_ROLES

    shown = False

    if is_tutor:
        tutor_slots = [s for s in db.get_tutor_slots(me) if db.is_upcoming(s)]
        for row in tutor_slots[:8]:
            shown = True
            with st.container(border=True):
                st.markdown(f"**{row['listing_title']}**")
                st.caption(
                    f"{db.pretty_date(row['slot_date'])} · {db.pretty_range(row)} · "
                    f"{row['location'] or 'Location TBD'}"
                )
                if row["status"] == "open":
                    st.info("Open availability")
                else:
                    st.success(f"Booked by {row.get('student_name') or 'student'}")

    student_bookings = [
        b for b in db.get_student_bookings(me)
        if b["status"] == "confirmed" and db.is_upcoming(b)
    ]
    for row in student_bookings[:8]:
        shown = True
        with st.container(border=True):
            st.markdown(f"**{row['listing_title']}**")
            st.caption(
                f"{db.pretty_date(row['slot_date'])} · {db.pretty_range(row)} · "
                f"{row['location'] or 'Location TBD'}"
            )
            st.write(f"Tutor: {row['tutor_name']}")

    if not shown:
        st.info("No upcoming items on your schedule yet.")


@st.dialog("Add availability")
def _add_availability_dialog(user):
    owned = listings.get_listings(owner=user["username"])
    tutoring = [
        item for item in owned
        if item["category"] == "Tutoring" and item["status"] != "closed"
    ]

    if not tutoring:
        st.info("Create a Tutoring listing first before adding schedule availability.")
        return

    selected_id = st.selectbox(
        "Tutoring listing",
        [item["id"] for item in tutoring],
        format_func=lambda x: next(i["title"] for i in tutoring if i["id"] == x)
    )
    listing = next(item for item in tutoring if item["id"] == selected_id)

    c1, c2 = st.columns(2)
    slot_date = c1.date_input("Date", value=date.today())
    start_time = c1.time_input("Start time", value=db.now_local().replace(hour=13, minute=0).time())
    end_time = c2.time_input("End time", value=db.now_local().replace(hour=14, minute=0).time())

    location = st.text_input("Location", value=listing.get("location") or "MRU campus")
    repeat_weeks = st.number_input("Repeat weekly for", min_value=1, max_value=12, value=1, step=1)

    if st.button("Save availability", type="primary", use_container_width=True):
        try:
            db.create_slots(
                listing_id=listing["id"],
                listing_title=listing["title"],
                tutor_username=user["username"],
                tutor_name=user["name"],
                slot_date=slot_date,
                start_time=start_time.strftime("%H:%M"),
                end_time=end_time.strftime("%H:%M"),
                location=location,
                repeat_weeks=repeat_weeks,
            )
            st.session_state["booking_notice"] = "Availability added to your schedule."
            st.rerun()
        except db.BookingError as exc:
            st.error(str(exc)))
