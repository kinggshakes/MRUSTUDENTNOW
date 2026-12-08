"""Direct messages for MRU Student Now.

Threads are tied to a listing. mainDash.py calls render() for the Messages
page. listings.py calls begin_chat() when someone hits Message on a listing.

Sample students in listings.DEMO_SELLERS reply once, so the inbox is usable
before two real accounts exist. Real students see the thread when they sign
in on this same app.
"""

import html
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st

from db_config import MESSAGES_DB

DB_PATH = MESSAGES_DB

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL DEFAULT 0,
    listing_title TEXT NOT NULL DEFAULT '',
    user_lo TEXT NOT NULL,
    user_hi TEXT NOT NULL,
    lo_label TEXT NOT NULL,
    hi_label TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    UNIQUE(listing_id, user_lo, user_hi)
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id INTEGER NOT NULL,
    sender TEXT NOT NULL,
    body TEXT NOT NULL,
    created_at TEXT NOT NULL,
    read_at TEXT
);

CREATE INDEX IF NOT EXISTS messages_by_conversation
    ON messages(conversation_id, id);
"""


class MessageError(ValueError):
    """Raised when a message cannot be sent. The text is safe to show."""


def _stamp():
    try:
        import database as booking_db

        return booking_db.now_local().strftime("%Y-%m-%d %H:%M")
    except Exception:
        return datetime.now().strftime("%Y-%m-%d %H:%M")


def _key(value):
    return (value or "").strip().lower()


def _connect():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript(SCHEMA)


def _demo_reply(label, listing_title):
    try:
        import listings
    except Exception:
        return None
    wanted = _key(label)
    for name, info in getattr(listings, "DEMO_SELLERS", {}).items():
        if _key(name) == wanted:
            reply = info.get("reply") or ""
            return reply.replace("{title}", listing_title or "this")
    return None


def begin_chat(sender, recipient, listing_id, listing_title):
    """Open (or create) a thread and stash a draft greeting."""
    conv_id = get_or_create(sender, recipient, listing_id, listing_title)
    title = (listing_title or "this listing").strip()
    st.session_state["active_conversation"] = conv_id
    st.session_state["message_prefill"] = f'Hi! Is "{title}" still available?'
    return conv_id


def get_or_create(sender, recipient, listing_id=0, listing_title=""):
    me, them = (sender or "").strip(), (recipient or "").strip()
    me_key, them_key = _key(me), _key(them)
    if not me_key or not them_key:
        raise MessageError("Choose someone to message.")
    if me_key == them_key:
        raise MessageError("You can't message yourself.")

    pair = sorted([(me_key, me), (them_key, them)])
    lo_key, lo_label = pair[0]
    hi_key, hi_label = pair[1]
    listing_id = int(listing_id or 0)
    title = (listing_title or "").strip()
    now = _stamp()

    init_db()
    with _connect() as conn:
        existing = conn.execute(
            """
            SELECT id FROM conversations
            WHERE listing_id = ? AND user_lo = ? AND user_hi = ?
            """,
            (listing_id, lo_key, hi_key),
        ).fetchone()
        if existing:
            return existing["id"]
        try:
            cursor = conn.execute(
                """
                INSERT INTO conversations (
                    listing_id, listing_title, user_lo, user_hi,
                    lo_label, hi_label, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (listing_id, title, lo_key, hi_key, lo_label, hi_label, now, now),
            )
        except sqlite3.IntegrityError:
            existing = conn.execute(
                """
                SELECT id FROM conversations
                WHERE listing_id = ? AND user_lo = ? AND user_hi = ?
                """,
                (listing_id, lo_key, hi_key),
            ).fetchone()
            return existing["id"]
        return cursor.lastrowid


def send_message(conversation_id, sender, body):
    text = (body or "").strip()
    if not text:
        raise MessageError("Write a message first.")
    text = text[:1000]
    sender_key = _key(sender)
    if not sender_key:
        raise MessageError("Sign in to send a message.")

    now = _stamp()
    init_db()
    with _connect() as conn:
        conv = conn.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (int(conversation_id),),
        ).fetchone()
        if conv is None:
            raise MessageError("That conversation is gone.")
        if sender_key not in (conv["user_lo"], conv["user_hi"]):
            raise MessageError("You are not part of this conversation.")

        conn.execute(
            """
            INSERT INTO messages (conversation_id, sender, body, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (conv["id"], sender_key, text, now),
        )
        conn.execute(
            "UPDATE conversations SET updated_at = ? WHERE id = ?",
            (now, conv["id"]),
        )

        other_key = conv["user_hi"] if sender_key == conv["user_lo"] else conv["user_lo"]
        other_label = conv["hi_label"] if other_key == conv["user_hi"] else conv["lo_label"]
        already = conn.execute(
            """
            SELECT 1 FROM messages
            WHERE conversation_id = ? AND sender = ?
            LIMIT 1
            """,
            (conv["id"], other_key),
        ).fetchone()
        reply = None if already else _demo_reply(other_label, conv["listing_title"])
        if reply:
            conn.execute(
                """
                INSERT INTO messages (conversation_id, sender, body, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (conv["id"], other_key, reply, now),
            )

    return True


def _as_dicts(rows):
    return [dict(row) for row in rows]


def list_conversations(username):
    me = _key(username)
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT c.*,
                (
                    SELECT COUNT(*) FROM messages m
                    WHERE m.conversation_id = c.id
                      AND m.sender != ?
                      AND m.read_at IS NULL
                ) AS unread,
                (
                    SELECT body FROM messages m2
                    WHERE m2.conversation_id = c.id
                    ORDER BY m2.id DESC LIMIT 1
                ) AS preview
            FROM conversations c
            WHERE c.user_lo = ? OR c.user_hi = ?
            ORDER BY c.updated_at DESC, c.id DESC
            """,
            (me, me, me),
        ).fetchall()
    return _as_dicts(rows)


def get_messages(conversation_id):
    init_db()
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (int(conversation_id),),
        ).fetchall()
    return _as_dicts(rows)


def mark_read(conversation_id, username):
    me = _key(username)
    init_db()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE messages
            SET read_at = ?
            WHERE conversation_id = ? AND sender != ? AND read_at IS NULL
            """,
            (_stamp(), int(conversation_id), me),
        )


def unread_count(username):
    me = _key(username)
    if not me:
        return 0
    init_db()
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT COUNT(*) AS n
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE m.sender != ?
              AND m.read_at IS NULL
              AND (c.user_lo = ? OR c.user_hi = ?)
            """,
            (me, me, me),
        ).fetchone()
    return int(row["n"] if row else 0)


def _other(conv, me):
    if conv["user_lo"] == _key(me):
        return conv["user_hi"], conv["hi_label"]
    return conv["user_lo"], conv["lo_label"]


def _bubble(mine, who_html, body, when):
    background = "#1B4F8A" if mine else "#142849"
    border = "none" if mine else "1px solid #304B70"
    margin = "margin-left:12%;" if mine else "margin-right:12%;"
    safe = html.escape(body).replace("\n", "<br>")
    return f"""
    <div style="background:{background};border:{border};border-radius:14px;
                padding:10px 12px;margin:8px 0;{margin}">
      <div style="display:flex;align-items:center;justify-content:space-between;
                  gap:8px;margin-bottom:4px;">
        {who_html}
        <span style="opacity:0.65;font-size:0.75rem;white-space:nowrap;">{html.escape(when)}</span>
      </div>
      <div style="line-height:1.4;">{safe}</div>
    </div>
    """


def render():
    """Draw the Messages page."""
    import accounts

    st.title("Messages")
    st.caption("Ask about a listing, then agree on a place and time. Threads stay in this app.")

    user = accounts.current_session_user()
    if user is None:
        st.info("Sign in on **My Account** to message other students.")
        if st.button("Go to My Account", type="primary"):
            st.session_state["switch_to"] = "Account"
            st.rerun()
        return

    me = user["username"]
    # Let the next run clear this thread from the sidebar badge before the title is drawn.
    st.session_state["viewing_messages"] = True
    prefill = st.session_state.pop("message_prefill", None)
    if st.session_state.get("active_conversation"):
        mark_read(st.session_state["active_conversation"], me)

    convos = list_conversations(me)
    active_id = st.session_state.get("active_conversation")
    if active_id and not any(item["id"] == active_id for item in convos):
        active_id = None
    if convos and active_id is None:
        active_id = convos[0]["id"]
        st.session_state["active_conversation"] = active_id

    inbox, thread = st.columns([1, 2], gap="medium")

    with inbox:
        st.markdown("##### Inbox")
        if not convos:
            st.caption("No conversations yet. Open a listing and press Message.")
            if st.button("Browse listings", use_container_width=True):
                st.session_state["switch_to"] = "Browse"
                st.rerun()
        for conv in convos:
            _other_key, other_label = _other(conv, me)
            title = conv["listing_title"] or "Direct message"
            dot = "● " if conv["unread"] else ""
            selected = conv["id"] == active_id
            st.markdown(accounts.person_html(other_label, 32), unsafe_allow_html=True)
            preview = (conv["preview"] or "No messages yet").replace("\n", " ")
            if len(preview) > 70:
                preview = preview[:67] + "..."
            st.caption(f"{dot}{title} — {preview}")
            if not selected and st.button(
                "Open",
                key=f"open_conv_{conv['id']}",
                use_container_width=True,
            ):
                st.session_state["active_conversation"] = conv["id"]
                st.rerun()

    with thread:
        conv = next((item for item in convos if item["id"] == active_id), None)
        if conv is None:
            st.subheader("No thread selected")
            st.write("Message a student from their listing. Sample listings will write back once.")
            return

        _other_key, other_label = _other(conv, me)
        person = accounts.resolve_person(other_label)
        draft_key = f"draft_{conv['id']}"
        if st.session_state.pop(f"clear_{conv['id']}", False):
            st.session_state[draft_key] = ""
        if prefill and st.session_state.get("active_conversation") == conv["id"]:
            st.session_state[draft_key] = prefill

        st.markdown(accounts.person_html(other_label, 48, show_program=True), unsafe_allow_html=True)
        if conv["listing_title"]:
            st.caption(f"About {conv['listing_title']}")
        if person.get("account"):
            st.caption("They will see this when they sign in on this app.")
        else:
            st.caption("Sample student — a reply is filled in so you can try the thread.")

        msgs = get_messages(conv["id"])
        if not msgs:
            st.info("Send a note. If this is a sample listing, they reply once.")

        for msg in msgs:
            mine = msg["sender"] == _key(me)
            if mine:
                who = accounts.person_html(user, 22)
            else:
                who = accounts.person_html(other_label, 22)
            st.markdown(
                _bubble(mine, who, msg["body"], msg["created_at"]),
                unsafe_allow_html=True,
            )

        st.write("")
        templates = (
            "Is this still available?",
            "Can we meet on campus?",
            "What condition is it in?",
        )
        chips = st.columns(len(templates))
        for column, template in zip(chips, templates):
            with column:
                if st.button(template, key=f"tpl_{conv['id']}_{template[:12]}", use_container_width=True):
                    st.session_state["message_prefill"] = template
                    st.session_state["active_conversation"] = conv["id"]
                    st.rerun()

        body = st.text_area(
            "Message",
            key=draft_key,
            placeholder="Write a message…",
            label_visibility="collapsed",
            height=90,
        )
        if st.button("Send", key=f"send_{conv['id']}", type="primary"):
            try:
                send_message(conv["id"], me, body)
            except MessageError as exc:
                st.error(str(exc))
                return
            st.session_state[f"clear_{conv['id']}"] = True
            st.rerun()
