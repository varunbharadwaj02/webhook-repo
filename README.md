# webhook-repo

A Flask-based GitHub webhook receiver that listens to events from "action-repo", stores them in MongoDB, and displays them in a live UI that auto-refreshes every 15 seconds.

## Project Structure

webhook-repo/
├── run.py
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── extensions.py
│   └── webhook/
│       ├── __init__.py
│       ├── routes.py
│       └── templates/
│           └── index.html

## Setup

1. Clone the repository and cd into it
2. Create virtual env: python -m venv venv
3. Activate: venv\Scripts\activate
4. Install: pip install -r requirements.txt
5. Make sure MongoDB is running locally
6. Run: python run.py — app starts at http://127.0.0.1:5000

## API Endpoints

POST /webhook/receiver — Receives GitHub webhook payloads  
GET  /webhook/events   — Returns latest 20 events as JSON  
GET  /webhook/         — Live UI dashboard  

## MongoDB Schema

_id         ObjectID  — MongoDB default ID  
request_id  string    — Commit hash or PR ID  
author      string    — GitHub username  
action      string    — PUSH / PULL_REQUEST / MERGE  
from_branch string    — Source branch  
to_branch   string    — Target branch  
timestamp   string    — Formatted UTC datetime  

## Application Flow

action-repo → GitHub Webhook → /webhook/receiver → MongoDB
                                                       ↑
                                  UI polls every 15s ──┘

## Related Repositories

action-repo: https://github.com/varunbharadwaj02/action-repo