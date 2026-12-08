import accounts
from getpass import getpass

password = getpass("Enter new demo password: ")

if len(password) < 8:
    raise ValueError("Password must be at least 8 characters.")

usernames = [
    "maya_chen",
    "jordan_hale",
    "priya_nair",
    "leo_okonkwo",
    "sofia_alvarez",
    "ethan_brooks",
    "aisha_rahman",
    "noah_kim"
]

with accounts.get_connection() as conn:

    for username in usernames:

        result = conn.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE username = ?
        """, (
            accounts.hash_password(password),
            username
        ))

        if result.rowcount:
            print(f"Password reset for {username}")
        else:
            print(f"Account not found: {username}")

print("Password reset complete.")
