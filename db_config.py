from pathlib import Path

# Root project directory
ROOT_DIR = Path(__file__).resolve().parent

# Database directory
DATA_DIR = ROOT_DIR / "data"

# Create the folder if it does not exist
DATA_DIR.mkdir(exist_ok=True)

# Database paths
ACCOUNTS_DB = DATA_DIR / "accounts.db"
LISTINGS_DB = DATA_DIR / "listings.db"
BOOKINGS_DB = DATA_DIR / "bookings.db"
MESSAGES_DB = DATA_DIR / "messages.db"
PUBLISHING_DB = DATA_DIR / "publishing.db"
