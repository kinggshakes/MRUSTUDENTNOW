#Your homepage and navigation
import streamlit as st

# Import teammates' modules
import accounts
import listings
import booking

st.set_page_config(
    page_title="MRU Student Now",
    page_icon="🎓",
    layout="wide"
)

# Shared login state
if "user" not in st.session_state:
    st.session_state.user = None

st.title("MRU Student Now")
st.write("Find tutors, share skills, and book learning sessions.")

# Navigation tabs
home, account, dashboard, calendar = st.tabs([
    "Home",
    "My Account",
    "Tutor Dashboard",
    "Scheduling & Booking"
])

with home:
    st.header("Welcome to MRU Student Now!")
    st.write(
        "Connect with other students for tutoring, "
        "programming assistance, and practical skill lessons."
    )

with account:
    accounts.render()

with dashboard:
    listings.render(st.session_state.user)

with calendar:
    booking.render(st.session_state.user)

