"""Turns failed tests into Freshservice tickets.

python connect.py example/results.xml --build 142
"""

import argparse
import html
import os
import sys

from freshservice import Freshservice, FreshserviceError
from results import Result, read_results


def handle(result: Result, build: str, service: Freshservice, dry_run: bool = False) -> str | None:
    """Does what is needed for one test and returns a line that says what it did."""
    ticket = service.find_open_ticket(result.tag)
    message = html.escape(result.message[:2000])  # the ticket text is HTML

    if result.passed and ticket is None:
        return None
    if result.passed:
        # Not closed automatically: a test that fails only sometimes would hide that way.
        if not dry_run:
            service.add_note(ticket, f"Passed in build {html.escape(build)}. Please check and close.")
        return f"note on ticket {ticket}: {result.name} passes again"
    if ticket is not None:
        if not dry_run:
            service.add_note(ticket, f"Failed again in build {html.escape(build)}.<pre>{message}</pre>")
        return f"note on ticket {ticket}: {result.name} failed again"
    if dry_run:
        return f"new ticket: {result.name}"
    ticket = service.create_ticket(
        subject=f"Test failed: {result.name}"[:255],
        description=f"First failed in build {html.escape(build)}.<pre>{message}</pre>",
        tag=result.tag)
    return f"new ticket {ticket}: {result.name}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Turns failed tests into Freshservice tickets.")
    parser.add_argument("results", help="JUnit XML file")
    parser.add_argument("--build", required=True, help="number or name of the build")
    parser.add_argument("--dry-run", action="store_true", help="only say what would happen")
    arguments = parser.parse_args()

    names = ["FRESHSERVICE_URL", "FRESHSERVICE_API_KEY", "FRESHSERVICE_EMAIL"]
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        print("Please set " + ", ".join(missing), file=sys.stderr)
        return 2
    service = Freshservice(*(os.environ[name] for name in names))
    try:
        for result in read_results(arguments.results):
            if line := handle(result, arguments.build, service, arguments.dry_run):
                print(("would do: " if arguments.dry_run else "") + line)
    except FreshserviceError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
