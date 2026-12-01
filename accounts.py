import streamlit as st
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path

DB_PATH = Path(__file__).parent / "accounts.db"


# -----------------------------------
# Database
# -----------------------------------

def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                first_name TEXT NOT NULL,
                last_name TEXT NOT NULL,
                username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                email TEXT UNIQUE NOT NULL COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL,
                program TEXT,
                interests TEXT,
                skills TEXT,
                experience TEXT,
                bio TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)


# -----------------------------------
# Password security
# -----------------------------------

def hash_password(password):

    salt = secrets.token_hex(16)

    hashed = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        600000
    ).hex()

    return salt + ":" + hashed


def verify_password(password, stored_hash):

    salt, expected = stored_hash.split(":")

    actual = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode(),
        bytes.fromhex(salt),
        600000
    ).hex()

    return hmac.compare_digest(actual, expected)


# -----------------------------------
# Account registration
# -----------------------------------

def register():

    st.subheader("Create an Account")

    col1, col2 = st.columns(2)

    with col1:
        first_name = st.text_input("First Name")

    with col2:
        last_name = st.text_input("Last Name")

    username = st.text_input("Username")

    email = st.text_input(
        "Email Address",
        placeholder="name@mtroyal.ca"
    )

    password = st.text_input(
        "Password",
        type="password"
    )

    confirm_password = st.text_input(
        "Confirm Password",
        type="password"
    )

    st.divider()

    st.subheader("Account Type")

    role = st.radio(
        "How would you like to use MRU Student Now?",
        ["Student", "Instructor", "Both"]
    )

    program = st.text_input("Program of Study")

    interests = ""
    skills = ""
    experience = ""

    # Student information
    if role in ["Student", "Both"]:

        st.subheader("Student Information")

        interests = st.text_area(
            "What would you like to learn?"
        )

    # Instructor information
    if role in ["Instructor", "Both"]:

        st.subheader("Instructor Information")

        skills = st.text_area(
            "Subjects and Skills You Teach"
        )

        experience = st.text_area(
            "Qualifications and Experience"
        )

    bio = st.text_area("About Me")

    if st.button(
        "Create Account",
        type="primary",
        use_container_width=True
    ):

        if not all([
            first_name.strip(),
            last_name.strip(),
            username.strip(),
            email.strip(),
            password
        ]):
            st.error("Complete all required fields.")
            return

        if "@" not in email:
            st.error("Enter a valid email address.")
            return

        if len(password) < 8:
            st.error(
                "Password must contain at least 8 characters."
            )
            return

        if password != confirm_password:
            st.error("Passwords do not match.")
            return

        try:

            with get_connection() as conn:

                conn.execute("""
                    INSERT INTO users (
                        first_name,
                        last_name,
                        username,
                        email,
                        password_hash,
                        role,
                        program,
                        interests,
                        skills,
                        experience,
                        bio
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    first_name.strip(),
                    last_name.strip(),
                    username.strip(),
                    email.strip().lower(),
                    hash_password(password),
                    role,
                    program,
                    interests,
                    skills,
                    experience,
                    bio
                ))

            st.success(
                "Account created! You can now sign in."
            )

        except sqlite3.IntegrityError:
            st.error("Username or email already exists.")


# -----------------------------------
# Sign in
# -----------------------------------

def login():

    st.subheader("Sign In")

    identifier = st.text_input("Username or Email")

    password = st.text_input(
        "Password",
        type="password",
        key="login_password"
    )

    if st.button(
        "Sign In",
        type="primary",
        use_container_width=True
    ):

        with get_connection() as conn:

            conn.row_factory = sqlite3.Row

            user = conn.execute("""
                SELECT * FROM users
                WHERE username = ? OR email = ?
            """, (
                identifier.strip(),
                identifier.strip()
            )).fetchone()

        if user and verify_password(
            password,
            user["password_hash"]
        ):

            # Shared session information
            st.session_state.user = {
                "id": user["id"],
                "username": user["username"],
                "name": user["first_name"] + " " +
                        user["last_name"],
                "email": user["email"],
                "role": user["role"]
            }

            st.rerun()

        else:
            st.error("Incorrect username or password.")


# -----------------------------------
# Profile management
# -----------------------------------

def profile():

    user = st.session_state.user

    st.title("My Profile")

    st.header(user["name"])
    st.caption("@" + user["username"])

    st.badge(user["role"])

    with get_connection() as conn:

        conn.row_factory = sqlite3.Row

        data = conn.execute("""
            SELECT * FROM users WHERE id = ?
        """, (user["id"],)).fetchone()

    if data is None:
        st.session_state.user = None
        st.rerun()

    st.divider()

    st.subheader("Personal Information")

    col1, col2 = st.columns(2)

    with col1:
        first_name = st.text_input(
            "First Name",
            value=data["first_name"]
        )

    with col2:
        last_name = st.text_input(
            "Last Name",
            value=data["last_name"]
        )

    st.text_input(
        "Username",
        value=data["username"],
        disabled=True
    )

    st.text_input(
        "Email",
        value=data["email"],
        disabled=True
    )

    program = st.text_input(
        "Program",
        value=data["program"] or ""
    )

    roles = ["Student", "Instructor", "Both"]

    role = st.radio(
        "Account Type",
        roles,
        index=roles.index(data["role"])
    )

    interests = data["interests"] or ""
    skills = data["skills"] or ""
    experience = data["experience"] or ""

    if role in ["Student", "Both"]:

        st.subheader("Learning Interests")

        interests = st.text_area(
            "Subjects you want to learn",
            value=interests
        )

    if role in ["Instructor", "Both"]:

        st.subheader("Instructor Profile")

        skills = st.text_area(
            "Subjects and Skills",
            value=skills
        )

        experience = st.text_area(
            "Qualifications and Experience",
            value=experience
        )

    bio = st.text_area(
        "Biography",
        value=data["bio"] or ""
    )

    if st.button(
        "Save Changes",
        type="primary"
    ):

        if not first_name.strip() or not last_name.strip():
            st.error("First and last name are required.")
            return

        with get_connection() as conn:

            conn.execute("""
                UPDATE users
                SET first_name = ?,
                    last_name = ?,
                    program = ?,
                    role = ?,
                    interests = ?,
                    skills = ?,
                    experience = ?,
                    bio = ?
                WHERE id = ?
            """, (
                first_name.strip(),
                last_name.strip(),
                program,
                role,
                interests,
                skills,
                experience,
                bio,
                user["id"]
            ))

        st.session_state.user["role"] = role

        st.session_state.user["name"] = (
            first_name.strip() + " " + last_name.strip()
        )

        st.success("Profile updated successfully.")
# -----------------------------------
# Account page entry point
# -----------------------------------

def render():

    initialize_database()

    if "user" not in st.session_state:
        st.session_state.user = None

    if st.session_state.user is not None:

        profile()

    else:

        st.title("My Account")

        sign_in, create_account = st.tabs([
            "Sign In",
            "Create Account"
        ])

        with sign_in:
            login()

        with create_account:
            register()
