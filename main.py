#Your homepage and navigation
import streamlit as st

st.set_page_config(page_title="MRU Student Now", layout="wide")


def _render_of(module_name):
    try:
        module = __import__(module_name)
    except Exception as exc:
        return exc
    render = getattr(module, "render", None)
    if callable(render):
        return render
    return None


pages = ["Home", "Listings"]
renders = {"Listings": _render_of("listings")}

for label, module_name in (("Accounts", "accounts"), ("Booking", "booking")):
    found = _render_of(module_name)
    if callable(found):
        pages.append(label)
        renders[label] = found

st.sidebar.title("MRU Student Now")
page = st.sidebar.radio("Navigate", pages)

if page == "Home":
    st.title("MRU Student Now")
    st.write("Your homepage and navigation")
else:
    render = renders.get(page)
    if isinstance(render, Exception):
        st.error(f"Could not open {page}: {render}")
    elif not callable(render):
        st.info(f"{page} is not ready yet.")
    else:
        render()
