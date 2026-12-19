import csv
import json
import os
import sys
import time
from datetime import datetime

import requests

CSV_FILE = "uptime.csv"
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

def save_result(result, path=CSV_FILE):
    """Append one result to the CSV, writing the header if the file is new."""
    is_new = not os.path.exists(path) or os.path.getsize(path) == 0
    with open(path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        if is_new:
            writer.writeheader()
        writer.writerow(result)

def print_report(path=CSV_FILE):
    try:
        with open(path, newline="", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        rows = []
    if not rows:
        print("No data yet. Run the monitor first.")
        return

    sites = {}
    for row in rows:
        site = sites.setdefault(row["url"], {"total": 0, "up": 0, "times": []})
        site["total"] += 1
        if row["status"] in ("OK", "WARN"):  
            site["up"] += 1
        if row["response_ms"]:  
            site["times"].append(float(row["response_ms"]))

    print(f"{'URL':<50}{'Checks':>7}{'Uptime':>9}{'Avg ms':>9}")
    for url, s in sites.items():
        uptime = 100 * s["up"] / s["total"]
        avg = f"{sum(s['times']) / len(s['times']):.0f}" if s["times"] else "-"
        print(f"{url:<50}{s['total']:>7}{uptime:>8.1f}%{avg:>9}")

def main():
    if "--report" in sys.argv:
        print_report()
        return

    with open("config.json", encoding="utf-8") as f:
        config = json.load(f)

    checks = [
        WebsiteCheck(
            site["url"],
            timeout=config.get("timeout_seconds", 5),
            slow_ms=config.get("slow_ms", 1000),
            expect=site.get("expect"),
        )
        for site in config["sites"]
    ]
    
    for check in checks:
        result = check.run()
        print(f"[{result['status']:<4}] {result['url']} - {result['detail']}")
        save_result(result)

if __name__ == "__main__":
    main()
