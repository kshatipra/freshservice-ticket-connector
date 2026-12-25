# Freshservice ticket connector

When an automated test fails at night, someone usually has to write a ticket the next morning. This script does it. It reads the test results and opens a ticket in Freshservice, a helpdesk tool.

What it does for each test:

| Test | Ticket already open? | Action |
|---|---|---|
| failed | no | opens a ticket |
| failed | yes | adds a note to it, no second ticket |
| passed | yes | adds a note that it passes again |
| passed | no | nothing |

It never closes a ticket. Some tests fail only now and then, and a ticket that closes itself would hide that.

To recognise a test later, each ticket gets a tag that is calculated from the test's name.

## Try it without an account

Needs Python 3.12 or newer.

```
pip install -r requirements.txt
python fake_freshservice.py
```

This starts a small fake Freshservice on your computer. In a second terminal (macOS or Linux):

```
export FRESHSERVICE_URL=http://127.0.0.1:5080
export FRESHSERVICE_API_KEY=test-key
export FRESHSERVICE_EMAIL=me@example.com
python connect.py example/results.xml --build 142
python connect.py example/results.xml --build 143
```

The first run prints

```
new ticket 1: test_display.test_colours
new ticket 2: test_network.test_ping
```

and the second one only adds notes:

```
note on ticket 1: test_display.test_colours failed again
note on ticket 2: test_network.test_ping failed again
```

For your own tests, `pytest --junitxml results.xml` writes the file it needs. With `--dry-run` it only says what it would do.

## Not tested with the real Freshservice

It follows the [official API description](https://api.freshservice.com) and has been tested against the fake server only. Before using it on a real account:

- Start with `--dry-run`. Then set the three variables to your own address, API key and email. Never put the key in a file that goes to GitHub.
- An account can require extra fields in a ticket. Then Freshservice refuses it, and the script prints which field is missing.
- The API description doesn't say how quickly a new ticket shows up in the search. If two runs follow each other within seconds, there could be a duplicate.

## The code

`results.py` reads the test results, `freshservice.py` talks to the API, and `connect.py` decides what to do. If Freshservice answers "too many requests", the script waits as long as it is told to and tries again. Tests: `pytest`
