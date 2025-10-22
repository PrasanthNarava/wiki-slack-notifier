import requests
import json
import sqlite3
import os
from dotenv import load_dotenv

# Configuration
load_dotenv()  # Loading environment file
# Declaring all the variable for authorization here
WIKI_URL = os.getenv("WIKI_URL")
API_TOKEN = os.getenv("API_TOKEN")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL")
DB_FILE = "data/wiki_monitor.db"

# GraphQL Setup for Authorization
GRAPHQL_ENDPOINT = f"{WIKI_URL}/graphql"
HEADERS = {"Authorization": f"Bearer {API_TOKEN}", "Content-Type": "application/json"}

# GraphQL Main Query to fetch wikijs API to get the pages data from WIKI
PAGES_QUERY = """
{
  pages {
    list {
      id
      path
      title
      updatedAt
    }
  }
}
"""


def setup_database():
    # Creating an SQLite3 database and creating pages table if not exists
    print(f"Setting up database at '{DB_FILE}'...")
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY,
                path TEXT NOT NULL,
                title TEXT NOT NULL,
                updatedAt TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()
        print("Database setup complete.")
        return True
    except sqlite3.Error as e:
        print(f"Database error: {e}")
        return False


def send_slack_notification(message):
    # Sends notification to slack channel based on the declared slack webhook URL
    if not SLACK_WEBHOOK_URL or "your-slack-webhook-url" in SLACK_WEBHOOK_URL:
        print("Slack Webhook URL is not configured. Skipping notification.")
        return

    print(f"Sending notification to Slack: {message}")
    try:
        payload = {"text": message}
        response = requests.post(
            SLACK_WEBHOOK_URL,
            data=json.dumps(payload),
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Error sending Slack notification: {e}")


def fetch_all_pages():
    # Fetches all pages from the Wiki.js GraphQL API.
    print("Attempting to fetch all pages from Wiki.js...")
    try:
        response = requests.post(
            GRAPHQL_ENDPOINT, headers=HEADERS, json={"query": PAGES_QUERY}, timeout=30
        )
        response.raise_for_status()
        data = response.json()

        if "errors" in data:
            print("GraphQL API returned an error:")
            print(json.dumps(data["errors"], indent=2))
            return None

        pages = data.get("data", {}).get("pages", {}).get("list", [])
        print(f"Successfully fetched {len(pages)} pages from the API.")
        return pages

    except requests.exceptions.RequestException as e:
        print(f"An error occurred while connecting to Wiki.js: {e}")
        return None
    except json.JSONDecodeError:
        print(
            f"Failed to decode the response from Wiki.js. The response was: {response.text}"
        )
        return None


def get_pages_from_db():
    # Retrieve pages from local SQLite Database
    try:
        conn = sqlite3.connect(DB_FILE)
        conn.row_factory = sqlite3.Row  # This allows accessing columns by name
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM pages")
        pages = cursor.fetchall()
        conn.close()
        # Convert the list of rows into a dictionary keyed by page ID for fast lookups
        # #We will use only the key values for comparision in upcoming functions
        return {page["id"]: dict(page) for page in pages}
    except sqlite3.Error as e:
        print(f"Database error while fetching pages: {e}")
        return {}


def sync_pages_to_db(pages_list):
    # Fully synchronizes the database with the latest list of pages
    if pages_list is None:
        return

    print("Starting full database sync...")
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()

        # Get all current page IDs from the fetched list
        latest_ids = {page["id"] for page in pages_list}

        # Delete pages from the DB that no longer exist in the wiki
        cursor.execute(
            "DELETE FROM pages WHERE id NOT IN ({})".format(
                ",".join("?" for _ in latest_ids)
            ),
            tuple(latest_ids),
        )
        print(f"Removed {cursor.rowcount} deleted pages from the database.")

        # Prepare data for bulk insertion/replacement
        pages_to_sync = [
            (page["id"], page["path"], page["title"], page["updatedAt"])
            for page in pages_list
        ]

        # Use INSERT OR REPLACE to add new pages and update existing ones
        cursor.executemany(
            """
            INSERT OR REPLACE INTO pages (id, path, title, updatedAt)
            VALUES (?, ?, ?, ?)
        """,
            pages_to_sync,
        )

        conn.commit()
        print(f"Successfully added/updated {cursor.rowcount} pages in the database.")
        conn.close()

    except sqlite3.Error as e:
        print(f"Database error during sync: {e}")


def check_for_changes():
    # The main logic to compare wiki state and send notifications
    print("\n--- Starting Wiki Change Detection ---")

    # 1. Get the current state from the Wiki.js API
    latest_pages_list = fetch_all_pages()
    if latest_pages_list is None:
        print("Could not fetch latest pages. Aborting check.")
        return

    # 2. Get the last known state from our database
    old_pages_map = get_pages_from_db()
    latest_pages_map = {page["id"]: page for page in latest_pages_list}

    # 3. Compare and find changes
    # Find new and updated pages
    for page_id, page_data in latest_pages_map.items():
        page_url = f"{WIKI_URL}/{page_data['path']}"
        if page_id not in old_pages_map:
            message = f"✅ New Page Created: *<{page_url}|{page_data['title']}>*"
            send_slack_notification(message)
        elif page_data["updatedAt"] > old_pages_map[page_id]["updatedAt"]:
            message = f"🔄 Page Updated: *<{page_url}|{page_data['title']}>*"
            send_slack_notification(message)

    # Find deleted pages
    for page_id, page_data in old_pages_map.items():
        if page_id not in latest_pages_map:
            # We can't link to a deleted page, so we just show the title
            message = (
                f"❌ Page Deleted: *{page_data['title']}* (Path: {page_data['path']})"
            )
            send_slack_notification(message)

    # 4. Update the database with the latest state for the next run
    sync_pages_to_db(latest_pages_list)
    print("--- Change Detection Complete ---\n")


# --- Main Execution ---
if __name__ == "__main__":
    # On the very first run, just populate the database.
    # On subsequent runs, check for changes.
    if not os.path.exists(DB_FILE):
        print("Database file not found. Performing initial setup and sync.")
        if setup_database():
            initial_pages = fetch_all_pages()
            sync_pages_to_db(initial_pages)
            print(
                "\nInitial sync complete. The database is now populated. Future runs will detect changes."
            )
    else:
        # Database exists, so we can run the check
        if setup_database():  # Still good to run setup to ensure table exists
            check_for_changes()
