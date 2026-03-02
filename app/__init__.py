from flask import Flask
from flask_cors import CORS

from app.extensions import mongo
from app.webhook.routes import webhook


def create_app():
    app = Flask(__name__)

    # MongoDB config
    app.config["MONGO_URI"] = "mongodb://localhost:27017/github_events"

    # Init extensions
    mongo.init_app(app)
    CORS(app)

    # Register blueprints
    app.register_blueprint(webhook)

    return app