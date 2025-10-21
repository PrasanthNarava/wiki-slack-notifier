# Wiki.js to Slack Channel Notifier

## Overview

This project provides a simple, containerized Python script that monitors a Wiki.js instance for changes and sends real-time notifications to a specified Slack channel. It's designed to keep teams informed about documentation updates without any manual intervention.

The script uses the Wiki.js GraphQL API to fetch page data and a local SQLite database to maintain the state of the pages between runs.


##  Features

-   **New Page Alerts**: Sends a notification when a new page is created.
-   **Page Update Alerts**: Sends a notification when an existing page is modified.
-   **Page Deletion Alerts**: Sends a notification when a page is deleted.
-   **Stateful**: Uses an SQLite database to track changes, preventing duplicate notifications on restart.
-   **Containerized**: Packaged with Docker for easy, cross-platform deployment.

---

##  Getting Started

### Prerequisites

-   [Docker](https://www.docker.com/get-started)
-   [Docker Compose](https://docs.docker.com/compose/install/)

### Installation & Configuration

1.  **Clone the repository:**
    ```bash
    git clone <your-repository-url>
    cd <repository-directory>
    ```

2.  **Create the configuration file:**
    Copy the example environment file to create your own local configuration. This file will store your secret credentials and is ignored by Git.
    ```bash
    cp .env.example .env
    ```

3.  **Edit the `.env` file:**
    Open the newly created `.env` file and add the required values for your environment.

    -   `WIKI_URL`: The base URL of your Wiki.js instance (e.g., `http://wiki.sirius`).
    -   `API_TOKEN`: A valid GraphQL API token generated from your Wiki.js admin panel.
    -   `SLACK_WEBHOOK_URL`: The incoming webhook URL for your Slack channel.

---

##  Running the Application

This application is designed to be run with Docker Compose.

1.  **Build and Run the Container:**
    From the project's root directory, run the following command. This will build the Docker image and start the container.
    ```bash
    docker-compose up --build
    ```
    To run the container in the background (detached mode), use:
    ```bash
    docker-compose up --build -d
    ```

2.  **How it Works:**
    The container will execute the `wiki_slack.py` script. On its first run, it will perform an initial sync to populate its database. On all subsequent runs, it will check for changes and send notifications accordingly.

3.  **Stopping the Container:**
    To stop the service, run:
    ```bash
    docker-compose down
    ```

---