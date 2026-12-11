import secrets
import hashlib
import time
from datetime import datetime, timedelta

import streamlit as st
import extra_streamlit_components as stx
import accounts

COOKIE_NAME = "mru_session"
SESSION_DAYS = 7


def cookie_manager():

    if "_cookie_manager" not in st.session_state:
        st.session_state["_cookie_manager"] = (
            stx.CookieManager(key="mru_cookies")
        )

    return st.session_state["_cookie_manager"]


def initialize():

    accounts.initialize_database()

    with accounts.get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS login_sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                expires_at INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)


def hash_token(token):

    return hashlib.sha256(token.encode()).hexdigest()


def create_session(user):

    initialize()

    token = secrets.token_urlsafe(32)

    expires = int(time.time()) + SESSION_DAYS * 86400

    with accounts.get_connection() as conn:

        conn.execute("""
            INSERT INTO login_sessions (
                token_hash, user_id, expires_at
            )
            VALUES (?, ?, ?)
        """, (
            hash_token(token),
            user["id"],
            expires
        ))

    st.session_state["_login_token"] = token

    cookie_manager().set(
        COOKIE_NAME,
        token,
        expires_at=datetime.now() + timedelta(
            days=SESSION_DAYS
        ),
        key="set_login_cookie"
    )


def restore_session():

    initialize()

    token = (
        st.session_state.get("_login_token")
        or st.context.cookies.get(COOKIE_NAME)
    )

    if not token:
        return

    with accounts.get_connection() as conn:

        conn.row_factory = accounts.sqlite3.Row

        user = conn.execute("""
            SELECT u.*
            FROM users AS u
            INNER JOIN login_sessions AS s
                ON u.id = s.user_id
            WHERE s.token_hash = ?
            AND s.expires_at > ?
        """, (
            hash_token(token),
            int(time.time())
        )).fetchone()

    if user:

        st.session_state["_login_token"] = token

        st.session_state.user = {
            "id": user["id"],
            "username": user["username"],
            "name": (
                user["first_name"] + " " +
                user["last_name"]
            ),
            "email": user["email"],
            "role": user["role"]
        }

    else:

        st.session_state.user = None
        st.session_state.pop("_login_token", None)


def logout():

    token = (
        st.session_state.get("_login_token")
        or st.context.cookies.get(COOKIE_NAME)
    )

    if token:

        with accounts.get_connection() as conn:

            conn.execute("""
                DELETE FROM login_sessions
                WHERE token_hash = ?
            """, (hash_token(token),))

    cookie_manager().delete(
        COOKIE_NAME,
        key="delete_login_cookie"
    )

    st.session_state.clear()
    st.session_state.user = None
