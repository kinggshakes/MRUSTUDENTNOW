import streamlit as st

# Import teammates' modules
# import accounts
# import listings
# import booking

st.set_page_config(
    page_title="MRU Student Now",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Shared login state
if "user" not in st.session_state:
    st.session_state.user = None


# Page functions

def home():
    st.header("Welcome to MRU Student Now!")
    st.write(
        "Connect with other students for tutoring, "
        "programming assistance, and practical skill lessons."
    )

def account():
    st.header("My Account")
    # accounts.render()

def dashboard():
    st.header("Tutor Dashboard")
    # listings.render(st.session_state.user)

def calendar():
    st.header("Scheduling & Booking")
    # booking.render(st.session_state.user)


# Sidebar title
st.sidebar.title("🎓 MRU Student Now")

# Navigation bar
nav = st.navigation([
    st.Page(home, title="Home", icon=":material/home:"),
    st.Page(account, title="My Account", icon=":material/person:"),
    st.Page(dashboard, title="Tutor Dashboard", icon=":material/dashboard:"),
    st.Page(calendar, title="Scheduling & Booking", icon=":material/calendar_month:")
], position="sidebar")

nav.run()
