"""Booking storage for MRU Student Now (phase 1).

booking.py draws the Scheduling & Booking page. This file holds the tables
and the booking rules, so the rules live in one place.

Tables (in bookings.db):
    slots    - a time a tutor is available, tied to one of their Tutoring listings
    bookings - a student's booking of a slot

Note: listings.py looks in this file for get_connection(), connect() or get_db()
and, if it finds one, stores listings here instead of listings.db (and skips
its sample listings). Those names are avoided on purpose so listings keeps
its own database.
"""

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TIMEZONE = ZoneInfo("America/Edmonton")
except Exception:  # no timezone data installed; fall back to server time
    TIMEZONE = None

from db_config import BOOKINGS_DB

DB_PATH = BOOKINGS_DB

MIN_MINUTES = 15
MAX_MINUTES = 4 * 60
MAX_REPEAT_WEEKS = 12

SCHEMA = """
CREATE TABLE IF NOT EXISTS slots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    listing_id INTEGER NOT NULL,
    listing_title TEXT NOT NULL,
    tutor_username TEXT NOT NULL,
    tutor_name TEXT NOT NULL,
    slot_date TEXT NOT NULL,
    start_time TEXT NOT NULL,
    end_time TEXT NOT NULL,
    location TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open'
        CHECK (status IN ('open', 'booked', 'cancelled')),
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slot_id INTEGER NOT NULL REFERENCES slots(id),
    student_username TEXT NOT NULL,
    student_name TEXT NOT NULL,
    student_email TEXT NOT NULL DEFAULT '',
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'confirmed'
        CHECK (status IN ('confirmed', 'cancelled')),
    cancelled_by TEXT,
    created_at TEXT NOT NULL,
    cancelled_at TEXT
);

-- A slot can only have one confirmed booking at a time.
CREATE UNIQUE INDEX IF NOT EXISTS one_active_booking_per_slot
    ON bookings(slot_id) WHERE status = 'confirmed';

CREATE INDEX IF NOT EXISTS slots_by_date ON slots(slot_date, start_time);
CREATE INDEX IF NOT EXISTS slots_by_tutor ON slots(tutor_username);
CREATE INDEX IF NOT EXISTS bookings_by_student ON bookings(student_username);
"""


class BookingError(ValueError):
    """Raised when a slot or booking breaks a rule. The message is safe to show."""


# -----------------------------------
# Connection
# -----------------------------------

def open_db():
    """Open bookings.db. Transactions are managed by _db()."""
    conn = sqlite3.connect(DB_PATH, timeout=10, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def _db(write=False):
    """Open, (optionally) lock for writing, commit or roll back, and close."""
    conn = open_db()
    try:
        if write:
            # Take the write lock up front so two people can't book the same slot.
            conn.execute("BEGIN IMMEDIATE")
        yield conn
        if write:
            conn.execute("COMMIT")
    except BaseException:
        if write and conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    finally:
        conn.close()


def init_db():
    with _db() as conn:
        conn.executescript(SCHEMA)


# -----------------------------------
# Time helpers
# -----------------------------------

def now_local():
    """Current Calgary time as a naive datetime (Streamlit Cloud runs on UTC)."""
    if TIMEZONE is None:
        return datetime.now().replace(second=0, microsecond=0)
    return datetime.now(TIMEZONE).replace(tzinfo=None, second=0, microsecond=0)


def _stamp():
    return now_local().strftime("%Y-%m-%d %H:%M")


def _hhmm(value):
    if isinstance(value, time):
        return value.strftime("%H:%M")
    try:
        return datetime.strptime(str(value).strip(), "%H:%M").strftime("%H:%M")
    except ValueError:
        raise BookingError("Times must look like 14:30.")


def _iso_date(value):
    if isinstance(value, datetime):
        value = value.date()
    if isinstance(value, date):
        return value.isoformat()
    try:
        return date.fromisoformat(str(value).strip()).isoformat()
    except ValueError:
        raise BookingError("Dates must look like 2026-12-01.")


def _minutes(hhmm):
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def is_upcoming(row):
    """True if a slot (or booking row with slot_date/start_time) hasn't started."""
    start = datetime.fromisoformat(f"{row['slot_date']}T{row['start_time']}")
    return start > now_local()


def _future_sql(prefix=""):
    """SQL + params matching slots that haven't started yet."""
    now = now_local()
    today, clock = now.date().isoformat(), now.strftime("%H:%M")
    sql = (
        f"({prefix}slot_date > ? OR "
        f"({prefix}slot_date = ? AND {prefix}start_time > ?))"
    )
    return sql, [today, today, clock]


def pretty_date(iso, long=False):
    day = date.fromisoformat(iso)
    text = day.strftime("%A, %B %d" if long else "%a %b %d")
    return text.replace(" 0", " ")


def pretty_time(hhmm):
    return datetime.strptime(hhmm, "%H:%M").strftime("%I:%M %p").lstrip("0")


def pretty_range(row):
    return f"{pretty_time(row['start_time'])} – {pretty_time(row['end_time'])}"


# -----------------------------------
# Tutor availability
# -----------------------------------

def create_slots(listing_id, listing_title, tutor_username, tutor_name,
                 slot_date, start_time, end_time, location="", repeat_weeks=1):
    """Add a slot (optionally repeated weekly). Returns the new slot ids.

    All-or-nothing: if any week clashes with an existing slot, none are added.
    """
    tutor_username = (tutor_username or "").strip()
    if not tutor_username:
        raise BookingError("Sign in to add availability.")

    first_day = date.fromisoformat(_iso_date(slot_date))
    start, end = _hhmm(start_time), _hhmm(end_time)

    length = _minutes(end) - _minutes(start)
    if length < MIN_MINUTES:
        raise BookingError(
            f"Sessions must end after they start and be at least {MIN_MINUTES} minutes."
        )
    if length > MAX_MINUTES:
        raise BookingError("Sessions can be at most 4 hours.")

    try:
        weeks = int(repeat_weeks)
    except (TypeError, ValueError):
        raise BookingError("Repeat weeks must be a number.")
    if not 1 <= weeks <= MAX_REPEAT_WEEKS:
        raise BookingError(f"Repeat for 1 to {MAX_REPEAT_WEEKS} weeks.")

    days = [(first_day + timedelta(weeks=i)).isoformat() for i in range(weeks)]

    if datetime.fromisoformat(f"{days[0]}T{start}") <= now_local():
        raise BookingError("That start time has already passed.")

    created = _stamp()
    with _db(write=True) as conn:
        for day in days:
            clash = conn.execute(
                """
                SELECT start_time, end_time FROM slots
                WHERE LOWER(tutor_username) = LOWER(?)
                  AND slot_date = ?
                  AND status != 'cancelled'
                  AND start_time < ? AND ? < end_time
                """,
                (tutor_username, day, end, start),
            ).fetchone()
            if clash:
                raise BookingError(
                    f"You already have a slot on {pretty_date(day)} "
                    f"({pretty_range(clash)})."
                )

        ids = []
        for day in days:
            cursor = conn.execute(
                """
                INSERT INTO slots (
                    listing_id, listing_title, tutor_username, tutor_name,
                    slot_date, start_time, end_time, location, status, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?)
                """,
                (
                    int(listing_id), str(listing_title), tutor_username,
                    (tutor_name or tutor_username).strip(),
                    day, start, end, (location or "").strip(), created,
                ),
            )
            ids.append(cursor.lastrowid)
        return ids


def remove_slot(slot_id, tutor_username):
    """Remove an open slot. Returns its listing id."""
    with _db(write=True) as conn:
        slot = conn.execute("SELECT * FROM slots WHERE id = ?", (int(slot_id),)).fetchone()
        if slot is None or slot["status"] == "cancelled":
            raise BookingError("That slot is already gone.")
        if slot["tutor_username"].lower() != (tutor_username or "").strip().lower():
            raise BookingError("You can only remove your own slots.")
        if slot["status"] == "booked":
            raise BookingError("Someone booked this slot. Cancel the session instead.")
        conn.execute("UPDATE slots SET status = 'cancelled' WHERE id = ?", (slot["id"],))
        return slot["listing_id"]


def get_tutor_slots(tutor_username):
    """A tutor's upcoming slots, with the student's details if booked."""
    future, params = _future_sql("s.")
    with _db() as conn:
        rows = conn.execute(
            f"""
            SELECT s.*,
                   b.id AS booking_id, b.student_username, b.student_name,
                   b.student_email, b.note
            FROM slots s
            LEFT JOIN bookings b ON b.slot_id = s.id AND b.status = 'confirmed'
            WHERE LOWER(s.tutor_username) = LOWER(?)
              AND s.status != 'cancelled'
              AND {future}
            ORDER BY s.slot_date, s.start_time
            """,
            [tutor_username] + params,
        ).fetchall()
    return [dict(row) for row in rows]


def slot_counts(listing_id):
    """(open, booked) counts of upcoming slots for a listing."""
    future, params = _future_sql()
    with _db() as conn:
        rows = conn.execute(
            f"""
            SELECT status, COUNT(*) AS n FROM slots
            WHERE listing_id = ? AND status IN ('open', 'booked') AND {future}
            GROUP BY status
            """,
            [int(listing_id)] + params,
        ).fetchall()
    counts = {row["status"]: row["n"] for row in rows}
    return counts.get("open", 0), counts.get("booked", 0)


# -----------------------------------
# Student bookings
# -----------------------------------

def get_open_slots(exclude_username=None):
    """Upcoming open slots, soonest first. Optionally hide one tutor's own slots."""
    future, params = _future_sql()
    sql = f"SELECT * FROM slots WHERE status = 'open' AND {future}"
    if exclude_username:
        sql += " AND LOWER(tutor_username) != LOWER(?)"
        params.append(exclude_username)
    sql += " ORDER BY slot_date, start_time"
    with _db() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


def book_slot(slot_id, student_username, student_name, student_email="", note=""):
    """Book an open slot. Returns the booking id."""
    student_username = (student_username or "").strip()
    if not student_username:
        raise BookingError("Sign in to book a session.")
    note = (note or "").strip()[:500]

    with _db(write=True) as conn:
        slot = conn.execute("SELECT * FROM slots WHERE id = ?", (int(slot_id),)).fetchone()
        if slot is None or slot["status"] == "cancelled":
            raise BookingError("That session is no longer available.")
        if slot["tutor_username"].lower() == student_username.lower():
            raise BookingError("You can't book your own session.")
        if not is_upcoming(slot):
            raise BookingError("That session has already started.")
        if slot["status"] == "booked":
            raise BookingError("Someone just booked that session. Pick another time.")

        clash = conn.execute(
            """
            SELECT s.listing_title, s.start_time, s.end_time
            FROM bookings b JOIN slots s ON s.id = b.slot_id
            WHERE LOWER(b.student_username) = LOWER(?)
              AND b.status = 'confirmed'
              AND s.slot_date = ?
              AND s.start_time < ? AND ? < s.end_time
            """,
            (student_username, slot["slot_date"], slot["end_time"], slot["start_time"]),
        ).fetchone()
        if clash:
            raise BookingError(
                f"You already have {clash['listing_title']} "
                f"that day ({pretty_range(clash)})."
            )

        conn.execute("UPDATE slots SET status = 'booked' WHERE id = ?", (slot["id"],))
        cursor = conn.execute(
            """
            INSERT INTO bookings (
                slot_id, student_username, student_name, student_email,
                note, status, created_at
            )
            VALUES (?, ?, ?, ?, ?, 'confirmed', ?)
            """,
            (
                slot["id"], student_username,
                (student_name or student_username).strip(),
                (student_email or "").strip(), note, _stamp(),
            ),
        )
        return cursor.lastrowid


def get_student_bookings(student_username):
    """Every booking a student has made, soonest first."""
    with _db() as conn:
        rows = conn.execute(
            """
            SELECT b.*, s.listing_id, s.listing_title, s.tutor_username,
                   s.tutor_name, s.slot_date, s.start_time, s.end_time, s.location
            FROM bookings b JOIN slots s ON s.id = b.slot_id
            WHERE LOWER(b.student_username) = LOWER(?)
            ORDER BY s.slot_date, s.start_time
            """,
            (student_username,),
        ).fetchall()
    return [dict(row) for row in rows]


def cancel_booking(booking_id, username):
    """Cancel a booking as the student or the tutor. Returns the listing id.

    Student cancels -> the slot opens up again.
    Tutor cancels   -> the slot is removed too.
    """
    who = (username or "").strip().lower()
    with _db(write=True) as conn:
        row = conn.execute(
            """
            SELECT b.*, s.listing_id, s.tutor_username, s.slot_date, s.start_time
            FROM bookings b JOIN slots s ON s.id = b.slot_id
            WHERE b.id = ?
            """,
            (int(booking_id),),
        ).fetchone()
        if row is None or row["status"] != "confirmed":
            raise BookingError("That booking is already cancelled.")

        is_student = row["student_username"].lower() == who
        is_tutor = row["tutor_username"].lower() == who
        if not (is_student or is_tutor):
            raise BookingError("You can only cancel your own sessions.")
        if not is_upcoming(row):
            raise BookingError("That session has already started.")

        conn.execute(
            """
            UPDATE bookings
            SET status = 'cancelled', cancelled_by = ?, cancelled_at = ?
            WHERE id = ?
            """,
            ("student" if is_student else "tutor", _stamp(), row["id"]),
        )
        conn.execute(
            "UPDATE slots SET status = ? WHERE id = ?",
            ("open" if is_student else "cancelled", row["slot_id"]),
        )
        return row["listing_id"]
