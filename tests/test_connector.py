import threading

import pytest
from werkzeug.serving import make_server

from connect import handle
from fake_freshservice import API_KEY, create_app
from freshservice import Freshservice, FreshserviceError
from results import Result, read_results

FAILED = Result("test_display.test_colours", False, "assert 1 < 0")
PASSED = Result("test_display.test_colours", True)


@pytest.fixture
def fake():
    """The fake Freshservice, running as a real web server."""
    app = create_app()
    server = make_server("127.0.0.1", 0, app)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    app.url = f"http://127.0.0.1:{server.server_port}"
    yield app
    server.shutdown()
    thread.join()


@pytest.fixture
def waits():
    return []


@pytest.fixture
def service(fake, waits):
    return Freshservice(fake.url, API_KEY, "tests@example.com", sleep=waits.append)


def test_reads_the_example():
    results = read_results("example/results.xml")
    assert [(r.name, r.passed) for r in results] == [
        ("test_display.test_brightness", True),
        ("test_display.test_colours", False),
        ("test_network.test_ping", False)]  # the skipped test is left out


def test_first_failure_opens_a_ticket(fake, service):
    handle(FAILED, "1", service)
    assert fake.tickets[0]["subject"] == "Test failed: test_display.test_colours"
    assert "assert 1 &lt; 0" in fake.tickets[0]["description"]


def test_second_failure_adds_a_note_and_no_ticket(fake, service):
    handle(FAILED, "1", service)
    handle(FAILED, "2", service)
    assert len(fake.tickets) == 1
    assert "Failed again in build 2" in fake.notes[0][1]


def test_failure_after_closing_opens_a_new_ticket(fake, service):
    handle(FAILED, "1", service)
    fake.tickets[0]["status"] = 5  # closed
    handle(FAILED, "2", service)
    assert len(fake.tickets) == 2


def test_passing_again_leaves_a_note_but_does_not_close(fake, service):
    handle(FAILED, "1", service)
    handle(PASSED, "2", service)
    assert "Passed in build 2" in fake.notes[0][1]
    assert fake.tickets[0]["status"] == 2


def test_passing_test_without_a_ticket_does_nothing(fake, service):
    assert handle(PASSED, "1", service) is None
    assert not fake.tickets and not fake.notes


def test_dry_run_changes_nothing(fake, service):
    assert handle(FAILED, "1", service, dry_run=True).startswith("new ticket")
    assert not fake.tickets


def test_waits_as_long_as_the_server_asks(fake, service, waits):
    fake.busy_answers = 2
    handle(FAILED, "1", service)
    assert waits == [7, 7]
    assert len(fake.tickets) == 1


def test_wrong_key(fake):
    with pytest.raises(FreshserviceError, match="refused the API key"):
        handle(FAILED, "1", Freshservice(fake.url, "wrong", "tests@example.com"))
