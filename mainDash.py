import html
import base64
from pathlib import Path

import streamlit as st

# Import teammates' modules
import accounts
import listings
import messages
import booking
import publishing

st.set_page_config(
    page_title="MRU Student Now",
    page_icon=str(Path(__file__).parent / "assets/mrunowlogo.svg") if (Path(__file__).parent / "assets/mrunowlogo.svg").exists() else "🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Shared session state
if "user" not in st.session_state:
    st.session_state.user = None

if "slide" not in st.session_state:
    st.session_state.slide = 0


# -----------------------------------
# CSS - Website appearance
# -----------------------------------

st.markdown("""
<style>

/* Sidebar fixed width */
[data-testid="stSidebar"][aria-expanded="true"] {
    width: 4500px !important;
    min-width: 350px !important;
    max-width: 5000px !important;
}

/* Disable sidebar resizing */
[data-testid="stSidebarResizeHandle"] {
    display: none !important;
}

/* Navigation buttons */
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    font-size: 16px;
    min-height: 52px;
    border: 1px solid #52769B;
    padding: 8px 12px;
    border-radius: 3px;
    background-color: #345C85;
    margin-bottom: 8px;
}

/* Navigation hover effect */
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background-color: #426F9C;
}

/* Sidebar buttons */
[data-testid="stSidebar"] button {
    font-size: 17px;
    min-height: 45px;
    border-radius: 3px;
}

/* Keep the last nav link clear of the pinned sign-out button */
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    padding-bottom: 90px;
}

/* Signed-in identity */
.me-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    border-radius: 4px;
    background: #294D74;
    border: 1px solid #52769B;
    margin: 4px 0 12px;
}
.me-name {
    font-weight: 700;
    line-height: 1.2;
}
.me-handle {
    opacity: 0.75;
    font-size: 0.85rem;
}

/* Sign out container */
.st-key-signout {
    position: fixed;
    bottom: 25px;
    width: 250px;
}

/* Slideshow container */
.st-key-slide_panel {
    min-height: 380px;
    background-color: #294D74;
    border: 1px solid #52769B;
    border-radius: 4px;
    padding: 30px;
    justify-content: center;
}

/* Slideshow action button */
.st-key-slide_action button {
    min-height: 45px;
    min-width: 160px;
}

.st-key-create_account_card {
    border: 1px solid #52769B;
    border-radius: 4px;
    padding: 8px 18px 18px;
    background: #294D74;
}

.slide-kicker {
    letter-spacing: 0.08em;
    text-transform: uppercase;
    font-size: 0.8rem;
    font-weight: 700;
    margin-bottom: 0.4rem;
}

[data-testid="stSidebar"] [data-testid="stPageLink"] a[aria-current="page"] {
    background: #507FAF;
    border-left: 4px solid #B5D8FF;
}
[data-testid="stMain"] button { border-radius: 4px; }
[class*="st-key-news_"] { background: #345C85; border-radius: 4px; }
[class*="st-key-article_"] { background: #345C85; border-radius: 4px; }
</style>
""", unsafe_allow_html=True)


# -----------------------------------
# Homepage slideshow
# -----------------------------------

def next_slide():
    st.session_state.slide = (
        st.session_state.slide + 1
    ) % 3


def previous_slide():
    st.session_state.slide = (
        st.session_state.slide - 1
    ) % 3


def home():

    st.title("MRU Student Now")
    st.caption("The student marketplace for Mount Royal. Buy, book, and message people who are already on campus.")

    # Editable slideshow content. Drop a jpg in assets/ to replace the gradient.
    slides = [
        {
            "image": "assets/slide1.jpg",
            "kicker": "Marketplace",
            "title": "Buy, sell, and share with MRU students",
            "description": "Textbooks, rides, housing, and everyday items from people who already know the campus.",
            "button": "Browse listings",
            "page": browse_page,
            "accent": "#4A90E2",
        },
        {
            "image": "assets/slide2.jpg",
            "kicker": "Tutoring",
            "title": "Book help around your class schedule",
            "description": "Find a student tutor, pick an open time, and meet on campus.",
            "button": "See open sessions",
            "page": calendar_page,
            "accent": "#3DDC97",
        },
        {
            "image": "assets/slide3.jpg",
            "kicker": "Messages",
            "title": "Ask about a listing before you commit",
            "description": "Message the student who posted it and agree on a pickup spot without leaving the app.",
            "button": "Open messages",
            "page": messages_page,
            "accent": "#D4B483",
        },
    ]

    slide = slides[st.session_state.slide]
    accent = slide["accent"]

    # Load background image if a teammate has added one.
    image_path = Path(__file__).parent / slide["image"]
    if image_path.exists():
        image_data = base64.b64encode(image_path.read_bytes()).decode()
        background = (
            f"linear-gradient(145deg, rgba(11,22,44,0.25), rgba(11,22,44,0.72)), "
            f"url('data:image/jpeg;base64,{image_data}') center/cover"
        )
    else:
        background = (
            f"radial-gradient(circle at top left, {accent} 0%, #294D74 52%, #203D60 100%)"
        )

    st.markdown(f"""
    <style>
    .st-key-slide_panel {{
        background: {background};
        border: 1px solid {accent};
    }}
    </style>
    """, unsafe_allow_html=True)

    # Slideshow panel
    with st.container(key="slide_panel"):

        st.markdown(
            f"<p class='slide-kicker' style='color:{accent};'>{html.escape(slide['kicker'])}</p>",
            unsafe_allow_html=True,
        )
        st.markdown("### " + slide["title"])
        st.write(slide["description"])

        left, center, right = st.columns([1, 5, 1])

        with left:
            st.button(
                "❮",
                key="previous_slide",
                on_click=previous_slide
            )

        with center:
            st.write("")

        with right:
            st.button(
                "❯",
                key="next_slide",
                on_click=next_slide
            )

        with st.container(key="slide_action"):
            if st.button(
                slide["button"],
                key=f"action_{st.session_state.slide}",
                type="primary",
            ):
                st.switch_page(slide["page"])

    # Slide indicators
    indicators = [
        "●" if i == st.session_state.slide else "○"
        for i in range(len(slides))
    ]

    st.markdown(
        f"<p style='text-align:center;font-size:24px;'>"
        f"{' '.join(indicators)}</p>",
        unsafe_allow_html=True
    )
        # Explore Marketplace button
    st.write("")

    left, center, right = st.columns([1, 2, 1])

    with center:
        if st.button(
            "Explore Marketplace",
            icon=":material/explore:",
            key="explore",
            use_container_width=True
        ):
            st.switch_page(browse_page)

    st.write("")

    # Create Account card
    with st.container(key="create_account_card"):

        st.markdown("## Create an Account")

        st.write(
            "Post what you have, book a tutor, and message other students. "
            "Add a profile photo so people know who they are meeting."
        )

        if st.button(
            "Get Started",
            icon=":material/person_add:",
            key="create_account"
        ):
            st.switch_page(account_page)

        if st.button(
            "Already have an account? Sign in",
            key="sign_in"
        ):
            st.switch_page(account_page)


    # Student Bulletin: latest community articles
    st.divider()
    st.header("The Student Bulletin")
    st.caption("Campus news, tutorials and student perspectives.")
    articles = publishing.latest_articles(3)
    if not articles:
        st.info("New student articles will appear here once published.")
    else:
        for column, article in zip(st.columns(3), articles):
            with column:
                with st.container(border=True, key=f"news_{article['id']}"):
                    st.caption(article["category"])
                    st.subheader(article["title"])
                    st.write(article["summary"])
                    st.caption(f"By {article['author']}")
                    if st.button("Read More", key=f"news_button_{article['id']}"):
                        st.session_state["selected_article"] = article["id"]
                        st.switch_page(publishing_page)
    if st.button("Explore All Articles", key="explore_articles"):
        st.switch_page(publishing_page)


# -----------------------------------
# Teammates' pages
# -----------------------------------

def account():
    accounts.render()


def browse():
    listings.render()


def dashboard():
    st.title("Tutor Dashboard")
    user = accounts.current_session_user()
    if user is None:
        st.info("Sign in to see your listings and tutoring times.")
        if st.button("Go to My Account", type="primary"):
            st.session_state["switch_to"] = "Account"
            st.rerun()
        return

    import database as booking_db

    booking_db.init_db()
    st.markdown(accounts.person_html(user, 56, show_program=True), unsafe_allow_html=True)
    st.caption(user["role"])

    mine = listings.get_listings(owner=user["username"])
    tutoring = [
        item for item in mine
        if item["category"] == "Tutoring" and item["status"] != "closed"
    ]
    is_tutor = user.get("role") in ("Instructor", "Both")
    slots = booking_db.get_tutor_slots(user["username"]) if is_tutor else []
    upcoming = [
        row for row in booking_db.get_student_bookings(user["username"])
        if row["status"] == "confirmed" and booking_db.is_upcoming(row)
    ]

    counts = st.columns(3)
    counts[0].metric("Your listings", len(mine))
    counts[1].metric("Tutoring posts", len(tutoring))
    counts[2].metric("Sessions you booked", len(upcoming))

    if not is_tutor:
        st.info(
            "Student accounts can browse, message, and book. "
            "Set your account type to Instructor or Both to post tutoring times."
        )

    st.subheader("Your listings")
    if not mine:
        st.write("Nothing posted yet.")
        if st.button("Post a listing", type="primary"):
            st.session_state["switch_to"] = "Browse"
            st.rerun()
    else:
        for item in mine:
            with st.container(border=True):
                st.markdown(f"**{item['title']}** · {item['category']}")
                st.caption(f"{item['status']} · {item['location'] or 'Campus'}")

    if is_tutor:
        st.subheader("Upcoming times you are offering")
        if not slots:
            st.caption("No upcoming times. Add them on Scheduling & Booking.")
        for slot in slots[:6]:
            who = "Open" if slot["status"] == "open" else f"Booked by {slot['student_name']}"
            st.write(
                f"{booking_db.pretty_date(slot['slot_date'])} · {booking_db.pretty_range(slot)} · "
                f"**{slot['listing_title']}** — {who}"
            )

    if upcoming:
        st.subheader("Sessions you booked")
        for row in upcoming[:6]:
            st.write(
                f"{booking_db.pretty_date(row['slot_date'])} · {booking_db.pretty_range(row)} · "
                f"**{row['listing_title']}** with {row['tutor_name']}"
            )


def calendar():
    booking.render(st.session_state.user)


def inbox():
    messages.render()


def publish():
    publishing.render()


# -----------------------------------
# Register pages
# -----------------------------------

home_page = st.Page(
    home,
    title="Home",
    icon=":material/home:"
)

browse_page = st.Page(
    browse,
    title="Browse Listings",
    icon=":material/search:"
)

_signed_in = accounts.current_session_user()
if st.session_state.pop("viewing_messages", False):
    _open_thread = st.session_state.get("active_conversation")
    if _signed_in and _open_thread:
        messages.mark_read(_open_thread, _signed_in["username"])
_unread = messages.unread_count(_signed_in["username"]) if _signed_in else 0
_messages_title = "Messages" if not _unread else f"Messages ({_unread})"

messages_page = st.Page(
    inbox,
    title=_messages_title,
    icon=":material/forum:"
)

account_page = st.Page(
    account,
    title="My Account",
    icon=":material/person:"
)

dashboard_page = st.Page(
    dashboard,
    title="Tutor Dashboard",
    icon=":material/dashboard:"
)

calendar_page = st.Page(
    calendar,
    title="Scheduling & Booking",
    icon=":material/calendar_month:"
)

publishing_page = st.Page(publish, title="Publishing Platform", icon=":material/book:")

pages = [
    home_page,
    browse_page,
    messages_page,
    calendar_page,
    dashboard_page,
    publishing_page,
    account_page,
]

nav = st.navigation(pages, position="hidden")

_jump = st.session_state.pop("switch_to", None)
_targets = {
    "Messages": messages_page,
    "Account": account_page,
    "Browse": browse_page,
    "Calendar": calendar_page,
    "Home": home_page,
    "Dashboard": dashboard_page,
    "Publishing": publishing_page,
}
if _jump in _targets:
    st.switch_page(_targets[_jump])


# -----------------------------------
# Custom sidebar
# -----------------------------------

with st.sidebar:

    title_col, logo_col = st.columns([4, 1], vertical_alignment="center")
    logo_path = Path(__file__).parent / "assets/mrunowlogo.svg"
    if logo_path.exists():
        logo_col.image(str(logo_path), width=42)
    st.caption("Independent student project")

    if _signed_in:
        st.markdown(
            f"<div class='me-card'>{accounts.person_html(_signed_in, 44)}</div>",
            unsafe_allow_html=True,
        )
        st.caption(_signed_in.get("role") or "")
    else:
        st.caption("Sign in to message students and post listings.")

    st.divider()

    for page in pages:
        st.page_link(page, use_container_width=True)
        
with st.sidebar:
    
       with st.container(key="signout"):

        if _signed_in:

            if st.button(
                "Sign Out",
                icon=":material/logout:",
                use_container_width=True
            ):
                st.session_state.clear()
                st.switch_page(home_page)

        else:

            if st.button(
                "Sign In",
                icon=":material/login:",
                use_container_width=True
            ):
                st.switch_page(account_page)

        if st.button(
            "Sign Out",
            icon=":material/logout:",
            use_container_width=True
        ):
            st.session_state.clear()
            st.switch_page(home_page)


nav.run()
