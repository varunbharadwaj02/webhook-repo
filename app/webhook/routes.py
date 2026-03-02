from flask import Blueprint, request, jsonify, render_template
from datetime import datetime, timezone

from app.extensions import mongo

webhook = Blueprint('Webhook', __name__, url_prefix='/webhook')


# ── Helpers ──────────────────────────────────────────────────────────────────

def ordinal(n):
    suffix = "th" if 11 <= n <= 13 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def format_timestamp(raw):
    """Accept ISO 8601 strings (with or without offset) and return formatted UTC string."""
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        dt = dt.astimezone(timezone.utc)
    except Exception:
        dt = datetime.now(timezone.utc)

    return f"{ordinal(dt.day)} {dt.strftime('%B %Y')} - {dt.strftime('%I:%M %p')} UTC"


# ── Webhook receiver ─────────────────────────────────────────────────────────

@webhook.route('/receiver', methods=["POST"])
def receiver():
    event_type = request.headers.get("X-GitHub-Event", "")
    payload = request.json

    if not payload:
        return jsonify({"error": "Empty payload"}), 400

    document = None

    # ── PUSH ──────────────────────────────────────────────────────────────────
    if event_type == "push":
        # Ignore branch deletions
        if payload.get("deleted", False):
            return jsonify({"status": "ignored"}), 200

        ref = payload.get("ref", "")
        to_branch = ref.replace("refs/heads/", "")
        author = payload.get("pusher", {}).get("name", "Unknown")
        head_commit = payload.get("head_commit", {})
        request_id = head_commit.get("id", "")
        timestamp_raw = head_commit.get("timestamp", "")

        document = {
            "request_id": request_id,
            "author": author,
            "action": "PUSH",
            "from_branch": "",
            "to_branch": to_branch,
            "timestamp": format_timestamp(timestamp_raw),
        }

    # ── PULL REQUEST / MERGE ──────────────────────────────────────────────────
    elif event_type == "pull_request":
        action = payload.get("action", "")
        pr = payload.get("pull_request", {})

        if action == "closed" and pr.get("merged", False):
            # MERGE
            author = (pr.get("merged_by") or {}).get("login", "Unknown")
            document = {
                "request_id": str(pr.get("id", "")),
                "author": author,
                "action": "MERGE",
                "from_branch": pr.get("head", {}).get("ref", ""),
                "to_branch": pr.get("base", {}).get("ref", ""),
                "timestamp": format_timestamp(pr.get("merged_at", "")),
            }

        elif action in ("opened", "reopened"):
            # PULL_REQUEST
            author = pr.get("user", {}).get("login", "Unknown")
            document = {
                "request_id": str(pr.get("id", "")),
                "author": author,
                "action": "PULL_REQUEST",
                "from_branch": pr.get("head", {}).get("ref", ""),
                "to_branch": pr.get("base", {}).get("ref", ""),
                "timestamp": format_timestamp(pr.get("created_at", "")),
            }

        else:
            return jsonify({"status": "ignored"}), 200

    else:
        return jsonify({"status": "event not handled"}), 200

    if document:
        mongo.db.events.insert_one(document)
        document.pop("_id", None)
        return jsonify({"status": "stored", "data": document}), 201

    return jsonify({"status": "no action"}), 200


# ── Events API (polled by the UI) ─────────────────────────────────────────────

@webhook.route('/events', methods=["GET"])
def get_events():
    events = list(mongo.db.events.find({}, {"_id": 0}).sort("_id", -1).limit(20))
    return jsonify(events)


# ── UI ────────────────────────────────────────────────────────────────────────

@webhook.route('/', methods=["GET"])
def index():
    return render_template("index.html")