"""A stand-in for Freshservice that keeps tickets in memory. Start it with: python fake_freshservice.py

It copies the three requests that this project uses, as described on https://api.freshservice.com
"""

import re

from flask import Flask, jsonify, request

API_KEY = "test-key"


def create_app() -> Flask:
    app = Flask(__name__)
    app.tickets = []
    app.notes = []
    app.busy_answers = 0  # answer this many requests with "too many requests"

    @app.before_request
    def check():
        if app.busy_answers:
            app.busy_answers -= 1
            return jsonify(message="too many requests"), 429, {"Retry-After": "7"}
        if not request.authorization or request.authorization.username != API_KEY:
            return jsonify(code="invalid_credentials", message="wrong key"), 401

    @app.get("/api/v2/tickets/filter")
    def find():
        # Understands only the one kind of query that freshservice.py sends.
        query = re.fullmatch(r"\"tag:'([\w-]+)' AND \(status:2 OR status:3\)\"", request.args["query"])
        if not query:
            return jsonify(message="the fake server does not know this query"), 400
        found = [t for t in app.tickets if query[1] in t["tags"] and t["status"] in (2, 3)]
        return jsonify(tickets=found, total=len(found))

    @app.post("/api/v2/tickets")
    def create():
        needed = {"subject", "description", "email", "status", "priority"}
        missing = sorted(needed - request.json.keys())
        if missing:
            return jsonify(message="Validation failed", errors=[
                {"field": name, "code": "missing_field"} for name in missing]), 400
        ticket = {"id": len(app.tickets) + 1, "tags": [], **request.json}
        app.tickets.append(ticket)
        print(f"  ticket {ticket['id']}: {ticket['subject']}", flush=True)
        return jsonify(ticket=ticket), 201

    @app.post("/api/v2/tickets/<int:ticket_id>/notes")
    def note(ticket_id):
        if ticket_id > len(app.tickets):
            return jsonify(message="not found"), 404
        app.notes.append((ticket_id, request.json["body"]))
        return jsonify(conversation={"ticket_id": ticket_id}), 201

    return app


if __name__ == "__main__":
    create_app().run(port=5080)
