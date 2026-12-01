import streamlit as st
import base64
from pathlib import Path

# Import teammates' modules
import accounts
import listings

import booking

st.set_page_config(
    page_title="MRU Student Now",
    page_icon="🎓",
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
[data-testid="stSidebar"] {
    width: 300px !important;
    min-width: 300px !important;
    max-width: 300px !important;
}

/* Disable sidebar resizing */
[data-testid="stSidebarResizeHandle"] {
    display: none !important;
}

/* Navigation buttons */
[data-testid="stSidebar"] [data-testid="stPageLink"] a {
    font-size: 18px;
    min-height: 55px;
    padding: 12px;
    border-radius: 10px;
    background-color: #1B3152;
    margin-bottom: 8px;
}

/* Navigation hover effect */
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover {
    background-color: #29466C;
}

/* Sidebar buttons */
[data-testid="stSidebar"] button {
    font-size: 17px;
    min-height: 45px;
    border-radius: 10px;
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
    background-color: #142849;
    border: 1px solid #304B70;
    border-radius: 16px;
    padding: 30px;
    justify-content: center;
}

/* Slideshow action button */
.st-key-slide_action button {
    min-height: 45px;
    min-width: 160px;
}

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

    # Editable slideshow content
    slides = [
        {
            "image": "assets/slide1.jpg",
            "title": "",
            "description": "",
            "button": ""
        },
        {
            "image": "assets/slide2.jpg",
            "title": "",
            "description": "",
            "button": ""
        },
        {
            "image": "assets/slide3.jpg",
            "title": "",
            "description": "",
            "button": ""
        }
    ]

    slide = slides[st.session_state.slide]

    # Load background image if available
    image_path = Path(__file__).parent / slide["image"]

    if image_path.exists():
        image_data = base64.b64encode(
            image_path.read_bytes()
        ).decode()

        st.markdown(f"""
        <style>
        .st-key-slide_panel {{
            background-image: url(
                'data:image/jpeg;base64,{image_data}'
            );
            background-size: cover;
            background-position: center;
        }}
        </style>
        """, unsafe_allow_html=True)

    # Slideshow panel
    with st.container(key="slide_panel"):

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

        # Embedded placeholder button
        with st.container(key="slide_action"):
            st.button(
                slide["button"] or "\u00a0",
                key=f"action_{st.session_state.slide}",
                disabled=True
            )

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
            "Join the MRU student community. "
            "Discover opportunities, share your skills "
            "and connect with other students."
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


# -----------------------------------
# Teammates' pages
# -----------------------------------

def account():
    accounts.render()


def browse():
    listings.render()


def dashboard():
    st.header("Tutor Dashboard")
    st.write("Create and manage your tutoring listings.")


def calendar():
    booking.render(st.session_state.user)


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

pages = [
    home_page,
    browse_page,
    account_page,
    dashboard_page,
    calendar_page
]

nav = st.navigation(pages, position="hidden")


# -----------------------------------
# Custom sidebar
# -----------------------------------

with st.sidebar:

    st.title("🎓 MRU Student Now")

    st.divider()

    for page in pages:
        st.page_link(page, use_container_width=True)

    with st.container(key="signout"):

        if st.button(
            "Sign Out",
            icon=":material/logout:",
            use_container_width=True
        ):
            st.session_state.clear()
            st.switch_page(home_page)


nav.run()
