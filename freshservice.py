"""The few parts of the Freshservice API (version 2) that this project needs."""

import time

import requests

OPEN, PENDING = 2, 3  # status numbers used by Freshservice
MEDIUM = 2            # priority


class FreshserviceError(Exception):
    pass


class Freshservice:
    def __init__(self, url: str, api_key: str, email: str, sleep=time.sleep):
        self.url = url.rstrip("/") + "/api/v2"
        self.email = email  # Freshservice wants to know who reports a ticket
        self.sleep = sleep
        self.session = requests.Session()
        self.session.auth = (api_key, "X")  # the key is the user name, the password is ignored

    def _request(self, method: str, path: str, **options) -> dict:
        for _ in range(4):
            try:
                answer = self.session.request(method, self.url + path, timeout=15, **options)
            except requests.RequestException as error:
                # Not tried again: the ticket may have been created although the answer got lost.
                raise FreshserviceError(f"no answer from Freshservice: {error}") from error
            if answer.status_code != 429:
                break
            # Too many requests. Freshservice says how long to wait.
            self.sleep(int(answer.headers.get("Retry-After", 30)))
        if answer.status_code in (401, 403):
            raise FreshserviceError("Freshservice refused the API key")
        if not answer.ok:
            raise FreshserviceError(f"{method} {path}: code {answer.status_code}, {answer.text[:300]}")
        return answer.json()

    def find_open_ticket(self, tag: str) -> int | None:
        query = f"\"tag:'{tag}' AND (status:{OPEN} OR status:{PENDING})\""
        tickets = self._request("GET", "/tickets/filter", params={"query": query})["tickets"]
        return tickets[0]["id"] if tickets else None

    def create_ticket(self, subject: str, description: str, tag: str) -> int:
        ticket = self._request("POST", "/tickets", json={
            "subject": subject, "description": description, "email": self.email,
            "status": OPEN, "priority": MEDIUM, "tags": [tag]})
        return ticket["ticket"]["id"]

    def add_note(self, ticket_id: int, text: str) -> None:
        self._request("POST", f"/tickets/{ticket_id}/notes", json={"body": text, "private": True})
