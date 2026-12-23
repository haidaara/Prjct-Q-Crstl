"""pytest plugin of G23: stops a run at the first test that fails on an ASSERTION and writes its name.
Other failures (an exception from inside the code, a crash) are listed but do not count as a catch."""
import json
import os

FOUND = {"caught": None, "message": "", "other": []}


def pytest_runtest_makereport(item, call):
    if call.excinfo is None or call.excinfo.typename in ("Skipped", "XFailed"):
        return
    if call.excinfo.typename in ("AssertionError", "Failed") and call.when == "call":
        FOUND["caught"], FOUND["message"] = item.nodeid, str(call.excinfo.value)[:200]
        item.session.shouldstop = "caught"
    else:
        FOUND["other"].append(f"{item.nodeid} ({call.excinfo.typename})")


def pytest_sessionfinish(session, exitstatus):
    FOUND["tests_run"], FOUND["exit"] = session.testscollected, int(exitstatus)
    with open(os.environ["G23_OUT"], "w") as f:
        json.dump(FOUND, f)
