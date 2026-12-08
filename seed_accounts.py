import accounts
import listings
from getpass import getpass
from db_config import LISTINGS_DB
import sqlite3


# Hard-coded sample accounts
DEMO_USERS = [
    ("Maya", "Chen", "maya_chen", "Both"),
    ("Jordan", "Hale", "jordan_hale", "Both"),
    ("Priya", "Nair", "priya_nair", "Student"),
    ("Leo", "Okonkwo", "leo_okonkwo", "Both"),
    ("Sofia", "Alvarez", "sofia_alvarez", "Student"),
    ("Ethan", "Brooks", "ethan_brooks", "Both"),
    ("Aisha", "Rahman", "aisha_rahman", "Student"),
    ("Noah", "Kim", "noah_kim", "Student")
]


def seed_accounts(password):

    accounts.initialize_database()

    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")

    with accounts.get_connection() as conn:

        for first, last, username, role in DEMO_USERS:

            name = f"{first} {last}"

            email = f"{first.lower()}.{last.lower()}@example.com"

            program = listings.DEMO_SELLERS[name]["program"]

            conn.execute("""
                INSERT OR IGNORE INTO users (
                    first_name,
                    last_name,
                    username,
                    email,
                    password_hash,
                    role,
                    program
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                first,
                last,
                username,
                email,
                accounts.hash_password(password),
                role,
                program
            ))

    print("Demo accounts created.")


def link_listings():

    # Initialize the existing listings database
    listings.get_listings()

    with sqlite3.connect(LISTINGS_DB) as conn:

        for first, last, username, role in DEMO_USERS:

            full_name = f"{first} {last}"

            conn.execute("""
                UPDATE listings
                SET owner = ?
                WHERE LOWER(owner) = LOWER(?)
            """, (
                username,
                full_name
            ))

    print("Listings linked to demo accounts.")


if __name__ == "__main__":

    password = getpass("Choose a local demo password: ")

    seed_accounts(password)
    link_listings()

    print("Database setup complete.")seed_accounts.py
