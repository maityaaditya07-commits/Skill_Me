import json
import os
import shutil
import sys
import time
from datetime import datetime

os.system("")  # enables ANSI colours on Windows terminals

CONFIG_FILE = "config.json"
HISTORY_FILE = "history.json"
COLOURS = {"OK": "\033[32m", "WARN": "\033[33m", "FAIL": "\033[31m"}
RESET = "\033[0m"

DEFAULT_CONFIG = {
    "history_limit": 50,
    "checks": [
        {"type": "disk", "path": ".", "warn_free_percent": 20, "fail_free_percent": 10},
        {"type": "folder_size", "folder": ".", "warn_mb": 500, "fail_mb": 1000},
        {"type": "large_file", "folder": ".", "warn_mb": 50, "fail_mb": 200},
        {"type": "file_age", "folder": ".", "max_age_days": 7},
    ],
}


# ---------- config ----------
def load_config():
    if not os.path.exists(CONFIG_FILE):  # create a starter config on first run
        with open(CONFIG_FILE, "w") as f:
            json.dump(DEFAULT_CONFIG, f, indent=2)
        print(f"Created {CONFIG_FILE} - edit it to change thresholds.")
    with open(CONFIG_FILE) as f:
        return json.load(f)


# ---------- checks ----------
def severity(value, warn, fail, higher_is_bad=True):
    if not higher_is_bad:
        value, warn, fail = -value, -warn, -fail
    if value >= fail:
        return "FAIL"
    if value >= warn:
        return "WARN"
    return "OK"


class Check:
    def __init__(self, name):
        self.name = name

    def result(self, status, detail):
        return {"name": self.name, "status": status, "detail": detail}

    def run(self):
        raise NotImplementedError("Subclasses must implement run()")


class DiskSpaceCheck(Check):
    def __init__(self, path, warn_free_percent, fail_free_percent):
        super().__init__(f"Disk space ({path})")
        self.path, self.warn, self.fail = path, warn_free_percent, fail_free_percent

    def run(self):
        try:
            u = shutil.disk_usage(self.path)
        except OSError as e:
            return self.result("FAIL", f"cannot read disk: {e}")
        free = u.free / u.total * 100
        status = severity(free, self.warn, self.fail, higher_is_bad=False)
        return self.result(status, f"{free:.1f}% free (warn<{self.warn}%, fail<{self.fail}%)")


class FolderSizeCheck(Check):
    def __init__(self, folder, warn_mb, fail_mb):
        super().__init__(f"Folder size ({folder})")
        self.folder, self.warn, self.fail = folder, warn_mb, fail_mb

    def run(self):
        if not os.path.isdir(self.folder):
            return self.result("FAIL", "folder not found")
        total = 0
        for root, _, files in os.walk(self.folder):
            for f in files:
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
        mb = total / 1024 / 1024
        return self.result(severity(mb, self.warn, self.fail),
                           f"{mb:.1f} MB (warn>{self.warn}, fail>{self.fail})")


class LargeFileCheck(Check):
    def __init__(self, folder, warn_mb, fail_mb):
        super().__init__(f"Large files ({folder})")
        self.folder, self.warn, self.fail = folder, warn_mb, fail_mb

    def run(self):
        if not os.path.isdir(self.folder):
            return self.result("FAIL", "folder not found")
        biggest, big_name = 0, "-"
        for root, _, files in os.walk(self.folder):
            for f in files:
                p = os.path.join(root, f)
                try:
                    s = os.path.getsize(p)
                except OSError:
                    continue
                if s > biggest:
                    biggest, big_name = s, p
        mb = biggest / 1024 / 1024
        return self.result(severity(mb, self.warn, self.fail), f"largest {mb:.1f} MB: {big_name}")


class FileAgeCheck(Check):
    """Stretch: WARN if no file in the folder is newer than max_age_days."""
    def __init__(self, folder, max_age_days):
        super().__init__(f"File age ({folder})")
        self.folder, self.days = folder, max_age_days

    def run(self):
        if not os.path.isdir(self.folder):
            return self.result("FAIL", "folder not found")
        newest = 0
        for root, _, files in os.walk(self.folder):
            for f in files:
                try:
                    newest = max(newest, os.path.getmtime(os.path.join(root, f)))
                except OSError:
                    pass
        if newest == 0:
            return self.result("WARN", "folder has no files")
        age = (time.time() - newest) / 86400
        status = "OK" if age <= self.days else "WARN"
        return self.result(status, f"newest file is {age:.1f} days old (max {self.days})")


# New check = new class + one line here. The main loop never changes.
CHECK_TYPES = {
    "disk": lambda c: DiskSpaceCheck(c["path"], c["warn_free_percent"], c["fail_free_percent"]),
    "folder_size": lambda c: FolderSizeCheck(c["folder"], c["warn_mb"], c["fail_mb"]),
    "large_file": lambda c: LargeFileCheck(c["folder"], c["warn_mb"], c["fail_mb"]),
    "file_age": lambda c: FileAgeCheck(c["folder"], c["max_age_days"]),
}


def build_checks(config):
    checks = []
    for entry in config["checks"]:
        factory = CHECK_TYPES.get(entry["type"])
        if factory is None:
            print(f"Unknown check type: {entry['type']}")
            continue
        checks.append(factory(entry))
    return checks


# ---------- history ----------
def load_history():
    try:
        with open(HISTORY_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(results, limit):
    history = load_history()
    history.append({"time": datetime.now().isoformat(timespec="seconds"), "results": results})
    history = history[-limit:]
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)


def print_summary():
    history = load_history()
    fails = {}
    for run in history:
        for r in run["results"]:
            fails.setdefault(r["name"], 0)
            if r["status"] == "FAIL":
                fails[r["name"]] += 1
    print(f"Failures across last {len(history)} run(s):")
    for name, n in fails.items():
        print(f"  {name}: {n}")


# ---------- main ----------
def main():
    if "--summary" in sys.argv:
        print_summary()
        return
    config = load_config()
    results = [c.run() for c in build_checks(config)]
    for r in results:
        print(f"{COLOURS[r['status']]}[{r['status']:<4}]{RESET} {r['name']}: {r['detail']}")
    save_history(results, config.get("history_limit", 50))


if __name__ == "__main__":
    main()
