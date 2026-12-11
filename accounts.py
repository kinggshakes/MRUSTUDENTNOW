import html
import mimetypes
import sqlite3
import hashlib
import hmac
import secrets
from pathlib import Path

import streamlit as st

import avatars

from db_config import ACCOUNTS_DB

DB_PATH = ACCOUNTS_DB

AVATAR_DIR = Path(__file__).parent / "avatars"
MAX_AVATAR_BYTES = 1_500_000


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
                avatar_path TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        columns = {row[1] for row in conn.execute("PRAGMA table_info(users)")}
        if "avatar_path" not in columns:
            conn.execute("ALTER TABLE users ADD COLUMN avatar_path TEXT")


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
            import auth_session

            auth_session.create_session(
            st.session_state.user
            )


            st.rerun()

        else:
            st.error("Incorrect username or password.")


# -----------------------------------
# Profile management
# -----------------------------------

def profile():

    user = st.session_state.user

    with get_connection() as conn:

        conn.row_factory = sqlite3.Row

        data = conn.execute("""
            SELECT * FROM users WHERE id = ?
        """, (user["id"],)).fetchone()

    if data is None:
        st.session_state.user = None
        st.rerun()

    person = resolve_person(user)
    photo, identity = st.columns([1, 4], vertical_alignment="center")

    with photo:
        st.markdown(
            avatars.img_html(person["name"], person["bytes"], person["mime"], 96),
            unsafe_allow_html=True,
        )

    with identity:
        st.title("My Profile")
        st.header(user["name"])
        st.caption("@" + user["username"])
        if (data["program"] or "").strip():
            st.caption(data["program"])
        st.badge(user["role"])

    uploaded = st.file_uploader(
        "Profile photo",
        type=["png", "jpg", "jpeg"],
        help="Shown on your listings, messages, and the sidebar. PNG or JPG, up to 1.5 MB.",
    )
    save_col, clear_col = st.columns(2)
    if save_col.button("Save photo", disabled=uploaded is None, use_container_width=True):
        try:
            store_avatar(user["id"], uploaded.getvalue(), uploaded.name)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.rerun()
    if data["avatar_path"] and clear_col.button("Remove photo", use_container_width=True):
        clear_avatar(user["id"])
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
    
    st.divider()
    import appointment_payments
    appointment_payments.render_account(user)
# -----------------------------------
# Profile pictures and public names
# -----------------------------------

def current_session_user():
    """The signed-in user dict, or None."""
    user = st.session_state.get("user")
    if isinstance(user, dict) and user.get("username"):
        return user
    return None


def get_public_profile(identifier):
    """Look up a user by username or email. Password hash is not returned."""
    identifier = (identifier or "").strip()
    if not identifier:
        return None
    initialize_database()
    with get_connection() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            """
            SELECT id, first_name, last_name, username, email, role,
                   program, bio, avatar_path
            FROM users
            WHERE username = ? COLLATE NOCASE OR email = ? COLLATE NOCASE
            """,
            (identifier, identifier),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "name": f"{row['first_name']} {row['last_name']}".strip(),
        "username": row["username"],
        "email": row["email"],
        "role": row["role"],
        "program": row["program"] or "",
        "bio": row["bio"] or "",
        "avatar_path": row["avatar_path"],
    }


def _read_avatar(path_value):
    if not path_value:
        return None, "image/jpeg"
    root = AVATAR_DIR.resolve()
    candidate = (Path(__file__).parent / path_value).resolve()
    if candidate != root and root not in candidate.parents:
        return None, "image/jpeg"
    if not candidate.is_file():
        return None, "image/jpeg"
    mime = mimetypes.guess_type(candidate.name)[0] or "image/jpeg"
    return candidate.read_bytes(), mime


def _demo_info(name):
    try:
        import listings
    except Exception:
        return None
    sellers = getattr(listings, "DEMO_SELLERS", {})
    wanted = (name or "").strip().lower()
    for key, info in sellers.items():
        if key.lower() == wanted:
            return info
    return None


def resolve_person(identifier):
    """Name, program, and photo bytes for a username, session user, or sample seller."""
    if isinstance(identifier, dict):
        username = identifier.get("username") or ""
        fallback = identifier.get("name") or username or "Student"
        profile = get_public_profile(username) if username else None
    else:
        fallback = (identifier or "").strip() or "Student"
        profile = get_public_profile(fallback)

    if profile:
        blob, mime = _read_avatar(profile.get("avatar_path"))
        return {
            "name": profile["name"] or fallback,
            "program": profile.get("program") or "",
            "username": profile.get("username") or "",
            "bytes": blob,
            "mime": mime,
            "account": True,
        }

    demo = _demo_info(fallback)
    return {
        "name": fallback,
        "program": (demo or {}).get("program") or "",
        "username": "",
        "bytes": None,
        "mime": "image/jpeg",
        "account": False,
    }


def person_html(identifier, size=36, show_program=False):
    """Inline avatar plus name, safe to drop into st.markdown."""
    person = resolve_person(identifier)
    detail = ""
    if show_program:
        program = person["program"] or "MRU student"
        detail = (
            '<span style="display:block;font-weight:400;opacity:0.75;font-size:0.8rem;">'
            f"{html.escape(program)}</span>"
        )
    return (
        '<span style="display:flex;align-items:center;gap:10px;min-width:0;">'
        f'{avatars.img_html(person["name"], person["bytes"], person["mime"], size)}'
        '<span style="font-weight:650;line-height:1.25;min-width:0;">'
        f'{html.escape(person["name"])}{detail}</span></span>'
    )


def store_avatar(user_id, data, filename):
    """Save a PNG or JPG for this user. Raises ValueError with a message to show."""
    if not data:
        raise ValueError("Choose a photo first.")
    if len(data) > MAX_AVATAR_BYTES:
        raise ValueError("Use a photo under 1.5 MB.")
    suffix = Path(filename or "").suffix.lower()
    if suffix not in {".png", ".jpg", ".jpeg"}:
        raise ValueError("Use a PNG or JPG.")
    stored = ".png" if suffix == ".png" else ".jpg"
    initialize_database()
    AVATAR_DIR.mkdir(exist_ok=True)
    for old in AVATAR_DIR.glob(f"{int(user_id)}.*"):
        old.unlink()
    path = AVATAR_DIR / f"{int(user_id)}{stored}"
    path.write_bytes(data)
    relative = f"avatars/{path.name}"
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET avatar_path = ? WHERE id = ?",
            (relative, int(user_id)),
        )
    return relative


def clear_avatar(user_id):
    initialize_database()
    for old in AVATAR_DIR.glob(f"{int(user_id)}.*"):
        old.unlink()
    with get_connection() as conn:
        conn.execute(
            "UPDATE users SET avatar_path = NULL WHERE id = ?",
            (int(user_id),),
        )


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
