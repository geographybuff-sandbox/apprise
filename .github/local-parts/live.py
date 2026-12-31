# ruff: noqa: T201
"""One request per service with a made-up key, or a saved reply replayed.

live.py capture|replay <file with replies> <expected exit code>
"""

import datetime
import json
import sys

import requests

import apprise
from apprise.cli import main

mode, store, expected = sys.argv[1], sys.argv[2], int(sys.argv[3])
K = "0123456789abcdef0123456789abcdef"
# service: made-up URL, text that the reply has to contain
SERVICES = {
    "join": (f"join://{K}/group.all", "User Not Authenticated"),
    "smsmgr": (f"smsmgr://{K}@12025550143", "ERROR|103|"),
    "qq": (f"qq://{K}", '"success":false'),
    "msg91": (
        "msg91://abc@0123456789abcdef01234567/12025550143",
        "flow ID or template ID is invalid",
    ),
    "signalgrid": (f"signalgrid://{K}/{'A' * 20}", '"code":"400"'),
    "stackfield": (
        "stackfield://01234567-89ab-4def-8123-456789abcdef",
        '"Result":"4034"',
    ),
}
saved = {}
if mode == "replay":
    with open(store, encoding="utf-8") as f:
        saved = json.load(f)
original = requests.Session.request
service = ""
calls = 0


def request(self, method, url, **kwargs):
    global calls
    calls += 1
    if mode == "capture":
        if service in saved:
            raise SystemExit(f"second request to {service} blocked")
        r = original(self, method, url, **kwargs)
        saved[service] = [r.status_code, r.content.decode("utf8", "replace")]
        return r
    r = requests.Response()
    r.status_code, r.encoding = saved[service][0], "utf-8"
    r._content = saved[service][1].encode()
    return r


requests.Session.request = request
now = datetime.datetime.now(datetime.timezone.utc)
print(f"{mode}: apprise from {apprise.__file__}, {now:%Y-%m-%d %H:%M:%S} UTC")
bad = 0
for service, (url, text) in SERVICES.items():
    calls, rc = 0, None
    try:
        main(args=["-v", "-b", "test", url], standalone_mode=True)
    except SystemExit as e:
        rc = e.code
    status, body = saved.get(service, (None, ""))
    ok = (status, rc, calls) == (200, expected, 1) and text in body
    bad += not ok
    print(f"{service}: HTTP {status} {body!r}")
    print(
        f"RESULT {service}: requests={calls} exit code={rc}"
        f" expected={expected} {'OK' if ok else 'DIFFERENT'}",
        flush=True,
    )
if mode == "capture":
    with open(store, "w", encoding="utf-8") as f:
        json.dump(saved, f, ensure_ascii=False, indent=1)
print(f"TOTAL {len(SERVICES) - bad} of {len(SERVICES)} as expected")
sys.exit(bad > 0)
