# Wiki.js → Slack Notifier

Containerized Python service that monitors a Wiki.js instance for changes and sends real-time notifications to a Slack channel.

Keeps teams informed about documentation updates (new pages, edits, and deletions) without manual checking.

---

## Features

- **New Page Alerts** — Notification when a page is created
- **Page Update Alerts** — Notification when an existing page is modified
- **Page Deletion Alerts** — Notification when a page is deleted
- **Stateful tracking** — Uses SQLite to remember previously seen pages and avoid duplicate notifications
- **Containerized** — Packaged with Docker for simple deployment

---

## How It Works

1. Connects to Wiki.js via the GraphQL API
2. Compares current pages against a local SQLite state database
3. Detects creates, updates, and deletes
4. Posts formatted messages to a Slack Incoming Webhook
5. Updates the local state so the next run only reports new changes

---

## Prerequisites

- Docker
- Docker Compose
- A Wiki.js instance with a GraphQL API token
- A Slack Incoming Webhook URL

---

## Quick Start

1. **Clone the repository**

```bash
git clone https://github.com/PrasanthNarava/wiki-slack-notifier.git
cd wiki-slack-notifier
```

2. **Configure environment**

```bash
cp .env.example .env
```

Edit `.env` and set:

```bash
WIKI_URL=http://your-wiki-instance
API_TOKEN=your_wikijs_graphql_token
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

3. **Run with Docker Compose**

```bash
# Foreground
docker-compose up --build

# Background
docker-compose up --build -d
```

4. **Stop the service**

```bash
docker-compose down
```

---

## Notes

- On the first run the service performs an initial sync and populates the SQLite database (no notifications are sent for existing pages).
- Subsequent runs only notify on actual changes.

---

**Author**: Prasanth Narava  
**Focus**: Lightweight automation • Documentation change awareness  
**Last Updated**: October 2026
