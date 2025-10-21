import pytest
import requests
import os
import time
from unittest.mock import patch

# Main script import 'wiki_slack.py', to test its functions.
import wiki_slack

# --- Part 1:GraphQL API Helper Functions to call WIKI API---

WIKI_URL = wiki_slack.WIKI_URL
API_TOKEN = wiki_slack.API_TOKEN
GRAPHQL_ENDPOINT = wiki_slack.GRAPHQL_ENDPOINT
HEADERS = wiki_slack.HEADERS

def create_test_page(path, title, content="Test Content"):
    """Uses the API to create a new page on the wiki."""
    mutation = f"""
        mutation {{
          pages {{
            create(
              content: "{content}",
              description: "Automated test page",
              editor: "markdown",
              isPublished: true,
              isPrivate: false,
              locale: "en",
              path: "{path}",
              tags: [],
              title: "{title}"
            ) {{
              responseResult {{ succeeded }}
              page {{ id }}
            }}
          }}
        }}
    """
    response = requests.post(GRAPHQL_ENDPOINT, headers=HEADERS, json={"query": mutation})
    response.raise_for_status()
    data = response.json()
    page_id = data['data']['pages']['create']['page']['id']
    print(f"\n[SETUP] Created test page '{title}' (ID: {page_id})")
    return page_id

def update_test_page(page_id, title, content):
    """
    Uses the API to update an existing page.
    **FIX:** Now updates content as well to ensure the timestamp changes.
    """
    mutation = f"""
        mutation {{
          pages {{
            update(id: {page_id}, title: "{title}", content: "{content}") {{
              responseResult {{ succeeded }}
            }}
          }}
        }}
    """
    requests.post(GRAPHQL_ENDPOINT, headers=HEADERS, json={'query': mutation}).raise_for_status()
    print(f"[SETUP] Updated page ID {page_id} with new title '{title}'")

def delete_test_page(page_id):
    """Uses the API to delete a page for cleanup."""
    mutation = f"""
        mutation {{
          pages {{
            delete(id: {page_id}) {{
              responseResult {{ succeeded }}
            }}
          }}
        }}
    """
    requests.post(GRAPHQL_ENDPOINT, headers=HEADERS, json={'query': mutation}).raise_for_status()
    print(f"[SETUP] Deleted test page ID {page_id}")


# --- Part 2: The "Clean Slate" - Pytest Fixture ---
@pytest.fixture(autouse=True)
def setup_and_teardown():
    """Ensures every test starts with a clean environment."""
    # SETUP (runs before each test)
    if os.path.exists(wiki_slack.DB_FILE):
        os.remove(wiki_slack.DB_FILE)
    
    yield
    
    # TEARDOWN (runs after each test)
    if os.path.exists(wiki_slack.DB_FILE):
        os.remove(wiki_slack.DB_FILE)
    print("\n[TEARDOWN] Test finished and database cleaned.")


# --- Part 3: calling automated Test Cases ---

@patch('wiki_slack.send_slack_notification')
def test_new_page_creation(mock_send_slack):
    """Automates TC-03: Detect New Page Creation"""
    # 1. ARRANGE: Set up the world for our test.
    wiki_slack.setup_database()
    wiki_slack.check_for_changes() # Initial sync to populate the DB.
    
    mock_send_slack.reset_mock()
    
    page_title = f"Automated Test Page {int(time.time())}"
    page_path = f"automated-tests/{int(time.time())}"
    page_id = create_test_page(page_path, page_title)

    # 2. Run the main function we want to test.
    wiki_slack.check_for_changes()

    # 3.Check if the result was what we expected.
    mock_send_slack.assert_called_once()
    message = mock_send_slack.call_args[0][0]
    assert "✅ New Page Created" in message
    assert page_title in message

    # Cleanup
    delete_test_page(page_id)


@patch('wiki_slack.send_slack_notification')
def test_page_update(mock_send_slack):
    """Automates TC-04: Detect Page Update"""
  
    page_title = "Original Title"
    page_path = f"automated-updates/{int(time.time())}"
    page_id = create_test_page(page_path, page_title)
    
    wiki_slack.setup_database()
    wiki_slack.check_for_changes() # Initial sync with the new page.
    mock_send_slack.reset_mock()

    time.sleep(1)
    updated_title = "This Title Has Been Updated"
    # **FIX:** Provide new content to ensure the update is significant.
    updated_content = "The content of this page has now been changed."
    update_test_page(page_id, updated_title, updated_content)

    # check for changes
    wiki_slack.check_for_changes()

    # Assert
    mock_send_slack.assert_called_once()
    message = mock_send_slack.call_args[0][0]
    assert "🔄 Page Updated" in message
    assert updated_title in message

    # Cleanup
    delete_test_page(page_id)


@patch('wiki_slack.send_slack_notification')
def test_page_deletion(mock_send_slack):
    """Automates TC-05: Detect Page Deletion"""
    # ARRANGE
    page_title = "This Page Will Be Deleted"
    page_path = f"automated-deletes/{int(time.time())}"
    page_id = create_test_page(page_path, page_title)

    wiki_slack.setup_database()
    wiki_slack.check_for_changes() # Sync the DB so it knows about our page.
    mock_send_slack.reset_mock()

    delete_test_page(page_id)

    # ACT
    wiki_slack.check_for_changes()

    # ASSERT
    mock_send_slack.assert_called_once()
    message = mock_send_slack.call_args[0][0]
    assert "❌ Page Deleted" in message
    assert page_title in message
