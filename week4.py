"""PySentinel - a small website uptime monitor.

Usage:
    python main.py                    run every check once
    python main.py watch --every 60   keep checking, alert, write status.html
    python main.py report             show uptime summary from uptime.csv
"""
import argparse
import csv
import html
import json
import os
import time
import webbrowser
from datetime import datetime
from pathlib import Path

import requests

CONFIG_FILE = "config.json"
CSV_FILE = "uptime.csv"
ALERT_LOG = "alerts.log"
STATUS_HTML = "status.html"
FIELDS = ["time", "url", "status_code", "response_ms", "status"]


class WebsiteCheck:
    def __init__(self, url, timeout=5, slow_ms=1000, expect=None):
        self.url = url
        self.timeout = timeout
        self.slow_ms = slow_ms
        self.expect = expect

    def run(self):
        code, ms = None, None
        start = time.perf_counter()
        try:
            response = requests.get(self.url, timeout=self.timeout)
            ms = round((time.perf_counter() - start) * 1000)
            code = response.status_code
            status, detail = self._classify(response, ms)
        except requests.exceptions.Timeout:
            status, detail = "FAIL", f"timed out after {self.timeout}s"
        except requests.exceptions.ConnectionError:
            status, detail = "FAIL", "could not connect (bad address, DNS or network down)"
        except requests.exceptions.RequestException as error:
            status, detail = "FAIL", f"request failed: {type(error).__name__}"

        return {
            "time": datetime.now().isoformat(timespec="seconds"),
            "url": self.url,
            "status_code": code,
            "response_ms": ms,
            "status": status,
            "detail": detail,
        }

    def _classify(self, response, ms):
        code = response.status_code
        if not 200 <= code < 300:
            return "FAIL", f"bad status {code} {response.reason}"
        if self.expect and self.expect.lower() not in response.text.lower():
            return "FAIL", f"page loaded but '{self.expect}' was not found"
        if ms > self.slow_ms:
            return "WARN", f"slow: {ms} ms (limit {self.slow_ms} ms)"
        return "OK", f"{code} in {ms} ms"


class AlertTracker:
    """Counts consecutive failures per check and decides when to alert.

    update() returns "ALERT" the moment a check reaches `threshold` failures
    in a row (only once per outage), "RECOVERED" when an alerting check is
    healthy again, and None otherwise.
    """

    def __init__(self, threshold=2):
        self.threshold = threshold
        self.fail_counts = {}
        self.alerting = set()

    def update(self, name, status):
        if status == "FAIL":
            count = self.fail_counts.get(name, 0) + 1
            self.fail_counts[name] = count
            if count == self.threshold:
                self.alerting.add(name)
                return "ALERT"
            return None

        self.fail_counts[name] = 0
        if name in self.alerting:
            self.alerting.discard(name)
            return "RECOVERED"
        return None


def log_alert(message, path=ALERT_LOG):
    """Print an alert and append it to the alert log with a timestamp."""
    stamp = datetime.now().isoformat(timespec="seconds")
    line = f"{stamp} {message}"
    print(line)
    with open(path, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def save_result(result, path=CSV_FILE):
    """Append one result to the CSV, writing the header if the file is new."""
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if is_new:
            writer.writeheader()
        writer.writerow(result)


def summarize(rows):
    """Turn CSV rows into {url: {"checks", "uptime", "avg_ms"}}.

    WARN counts as up. avg_ms is None when no response time was recorded.
    """
    sites = {}
    for row in rows:
        site = sites.setdefault(row["url"], {"total": 0, "up": 0, "times": []})
        site["total"] += 1
        if row["status"] in ("OK", "WARN"):
            site["up"] += 1
        if row["response_ms"]:
            site["times"].append(float(row["response_ms"]))

    return {
        url: {
            "checks": s["total"],
            "uptime": 100 * s["up"] / s["total"],
            "avg_ms": sum(s["times"]) / len(s["times"]) if s["times"] else None,
        }
        for url, s in sites.items()
    }


def print_report(path=CSV_FILE):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        rows = []
    if not rows:
        print("No data yet. Run the monitor first.")
        return

    print(f"{'URL':<50}{'Checks':>7}{'Uptime':>9}{'Avg ms':>9}")
    for url, s in summarize(rows).items():
        avg = f"{s['avg_ms']:.0f}" if s["avg_ms"] is not None else "-"
        print(f"{url:<50}{s['checks']:>7}{s['uptime']:>8.1f}%{avg:>9}")


STATUS_COLOURS = {"OK": "#2e7d32", "WARN": "#f9a825", "FAIL": "#c62828"}


def build_status_html(results, refresh=60):
    """Return the status page as an HTML string."""
    rows = []
    for r in results:
        colour = STATUS_COLOURS.get(r["status"], "#757575")
        ms = "-" if r["response_ms"] is None else f"{r['response_ms']} ms"
        rows.append(
            "<tr>"
            f"<td>{html.escape(r['url'])}</td>"
            f"<td style=\"background:{colour};color:#fff;font-weight:bold;"
            f"text-align:center\">{html.escape(r['status'])}</td>"
            f"<td>{html.escape(r['detail'])}</td>"
            f"<td>{html.escape(ms)}</td>"
            f"<td>{html.escape(r['time'])}</td>"
            "</tr>"
        )
    updated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="{int(refresh)}">
<title>PySentinel status</title>
<style>
  body {{ font-family: system-ui, sans-serif; margin: 2rem; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #ddd; padding: 8px 12px; text-align: left; }}
  th {{ background: #f0f0f0; }}
</style>
</head>
<body>
<h1>PySentinel status</h1>
<p>Last updated {updated}. This page reloads every {int(refresh)}s.</p>
<table>
<tr><th>Site</th><th>Status</th><th>Detail</th><th>Response</th><th>Last checked</th></tr>
{chr(10).join(rows)}
</table>
</body>
</html>
"""


def write_status_html(results, path=STATUS_HTML, refresh=60):
    Path(path).write_text(build_status_html(results, refresh), encoding="utf-8")
    return path


def load_config(path=CONFIG_FILE):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_checks(config):
    return [
        WebsiteCheck(
            site["url"],
            timeout=config.get("timeout_seconds", 5),
            slow_ms=config.get("slow_ms", 1000),
            expect=site.get("expect"),
        )
        for site in config["sites"]
    ]


def run_round(checks, tracker=None):
    """Run every check once, save results, and raise alerts. Returns the results."""
    results = []
    for check in checks:
        result = check.run()
        print(f"[{result['status']:<4}] {result['url']} - {result['detail']}")
        save_result(result)
        results.append(result)

        event = tracker.update(result["url"], result["status"]) if tracker else None
        if event == "ALERT":
            log_alert(
                f"ALERT {result['url']} failed {tracker.threshold} times in a row: "
                f"{result['detail']}"
            )
        elif event == "RECOVERED":
            log_alert(f"RECOVERED {result['url']} is OK again ({result['detail']})")
    return results


def watch(config, every=60, rounds=None, open_browser=True):
    """Run checks in a loop until Ctrl+C (or `rounds` rounds, if given)."""
    checks = build_checks(config)
    tracker = AlertTracker(config.get("alert_after", 2))
    opened = False
    round_no = 0
    print(f"Watching {len(checks)} sites every {every}s. Press Ctrl+C to stop.")
    try:
        while rounds is None or round_no < rounds:
            round_no += 1
            print(f"\n--- Round {round_no} at {datetime.now():%H:%M:%S} ---")
            results = run_round(checks, tracker)
            path = write_status_html(results, refresh=every)
            if open_browser and not opened:
                webbrowser.open(Path(path).resolve().as_uri())
                opened = True
            if rounds is None or round_no < rounds:
                time.sleep(every)
    except KeyboardInterrupt:
        print("\nStopped. Goodbye!")


def main(argv=None):
    parser = argparse.ArgumentParser(description="PySentinel website uptime monitor")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("run", help="run every check once (default)")
    sub.add_parser("report", help="show uptime summary from uptime.csv")
    w = sub.add_parser("watch", help="check repeatedly, alert and write status.html")
    w.add_argument("--every", type=float, default=60, help="seconds between rounds")
    w.add_argument("--rounds", type=int, help="stop after this many rounds")
    w.add_argument("--no-browser", action="store_true", help="don't open status.html")
    args = parser.parse_args(argv)

    if args.command == "report":
        print_report()
    elif args.command == "watch":
        watch(load_config(), args.every, args.rounds, not args.no_browser)
    else:
        run_round(build_checks(load_config()))


# ---------------------------------------------------------------------------
# Tests: run with `pytest main.py` (no real network requests are made)
# ---------------------------------------------------------------------------

def _fake_response(code=200, text="Hello Example", reason="OK"):
    from unittest.mock import MagicMock

    response = MagicMock()
    response.status_code = code
    response.text = text
    response.reason = reason
    return response


def test_classify_thresholds():
    check = WebsiteCheck("https://example.test", slow_ms=1000, expect="example")
    cases = [
        (200, "Hello Example", 100, "OK"),
        (200, "Hello Example", 1500, "WARN"),
        (404, "Hello Example", 100, "FAIL"),
        (200, "nothing here", 100, "FAIL"),
    ]
    for code, text, ms, expected in cases:
        status, _ = check._classify(_fake_response(code, text), ms)
        assert status == expected


def test_one_failure_does_not_alert():
    assert AlertTracker(threshold=2).update("site", "FAIL") is None


def test_two_failures_alert_once_then_recover():
    tracker = AlertTracker(threshold=2)
    assert tracker.update("site", "FAIL") is None
    assert tracker.update("site", "FAIL") == "ALERT"
    assert tracker.update("site", "FAIL") is None  # no repeat alerts
    assert tracker.update("site", "OK") == "RECOVERED"
    assert tracker.update("site", "OK") is None


def test_success_resets_failure_count_and_sites_are_independent():
    tracker = AlertTracker(threshold=2)
    tracker.update("a", "FAIL")
    tracker.update("a", "OK")
    assert tracker.update("a", "FAIL") is None  # count restarted
    assert tracker.update("b", "FAIL") is None
    assert tracker.update("a", "FAIL") == "ALERT"


def test_summarize_uptime_and_average():
    rows = [
        {"url": "a", "status": "OK", "response_ms": "100"},
        {"url": "a", "status": "WARN", "response_ms": "300"},
        {"url": "a", "status": "FAIL", "response_ms": ""},
        {"url": "a", "status": "FAIL", "response_ms": ""},
        {"url": "dead", "status": "FAIL", "response_ms": ""},
    ]
    summary = summarize(rows)
    assert summary["a"]["checks"] == 4
    assert summary["a"]["uptime"] == 50.0  # OK and WARN count as up
    assert summary["a"]["avg_ms"] == 200.0  # blank times are ignored
    assert summary["dead"]["uptime"] == 0.0
    assert summary["dead"]["avg_ms"] is None


def test_connection_error_is_a_fail():
    from unittest.mock import patch

    with patch("main.requests.get", side_effect=requests.exceptions.ConnectionError) as get:
        result = WebsiteCheck("https://down.test").run()
    assert result["status"] == "FAIL"
    assert result["status_code"] is None
    assert "could not connect" in result["detail"]
    get.assert_called_once()


def test_timeout_is_a_fail():
    from unittest.mock import patch

    with patch("main.requests.get", side_effect=requests.exceptions.Timeout):
        result = WebsiteCheck("https://slow.test", timeout=3).run()
    assert result["status"] == "FAIL"
    assert "timed out after 3s" in result["detail"]


def test_healthy_site_is_ok():
    from unittest.mock import patch

    with patch("main.requests.get", return_value=_fake_response(200, "Hello Example")):
        result = WebsiteCheck("https://up.test", expect="example").run()
    assert result["status"] == "OK"
    assert result["status_code"] == 200


def test_status_page_shows_results_and_escapes_html():
    results = [{"url": "https://a.test/<x>", "status": "FAIL", "detail": "boom",
                "response_ms": None, "time": "2026-12-19T10:00:00"}]
    page = build_status_html(results, refresh=30)
    assert 'http-equiv="refresh" content="30"' in page
    assert "FAIL" in page and "#c62828" in page
    assert "&lt;x&gt;" in page and "<x>" not in page


if __name__ == "__main__":
    main()
