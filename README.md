# Skill_Me
This is where I will push all my Skill Me Python Developer Projects of my entire internship time span 

Week 1 : Computer Health Monitor

A simple Python tool that scans a folder and reports on disk space, folder size, the largest files, and file types. Each run is logged to a text file so you can track changes over time.

## Features

- Shows total, used, and free disk space, plus free space percentage
- Calculates the total size of a folder and everything inside it
- Lists the 5 largest files in the folder tree
- Counts files by extension (sorted from most to least common)
- Appends a timestamped summary to `health_log.txt` after each run

## Requirements

- Python 3.7 or newer
- No third-party packages needed (uses only the standard library:
  `heapq`, `os`, `shutil`, `collections`, `datetime`)

## Installation

Clone the repository:

```bash
git clone https://github.com/your-username/computer-health-monitor.git
cd computer-health-monitor
```

## Usage

Run the script:

```bash
python week1.py
```

When prompted, enter a folder path to scan. Press Enter to scan the current folder.

Example:

```
COMPUTER HEALTH MONITOR

Enter folder path to scan (Enter = current folder): C:\Users\you\Downloads
```

You can also type `~` at the prompt to mean your home folder.

## Sample Output

```
HEALTH REPORT
Timestamp:      2026-12-10 14:32:05
Scanned Folder: C:\Users\you\Downloads

--- DISK USAGE ---
Total Space : 476.94 GB
Used Space  : 312.45 GB
Free Space  : 164.49 GB
Free Space %: 34.5%

--- FOLDER SIZE ---
Total Size: 8.2 GB

--- TOP 5 LARGEST FILES ---
1. setup.exe
   Size: 2.1 GB
   Path: C:\Users\you\Downloads\setup.exe
...

--- FILE EXTENSIONS ---
.pdf: 124 files
.jpg: 87 files
...

====================================
            REPORT COMPLETE
====================================

[OK] Summary saved to /path/to/health_log.txt
```

## How It Works

1. **Input:** Reads the folder path, expands `~`, and checks that the folder exists.
2. **Disk usage:** `disk_usage_gb()` uses `shutil.disk_usage` to get total, used, and free space for the drive that holds the folder, converted to GB.
3. **Single scan:** `scan_folder()` walks the folder tree once with `os.walk`, collecting:
   - the total size of all files,
   - a count of files per extension (using `Counter`),
   - the top 5 largest files (using a min-heap of size 5, so it never stores more than 5 entries).
4. **Report:** `print_report()` prints all results to the console.
5. **Logging:** `save_log()` appends one line to `health_log.txt`. The log file is always created next to the script, no matter which folder you run it from.

Files that can't be read (for example, due to permissions) are skipped, so the scan keeps going.

## Log File

Each run appends a line to `health_log.txt` in the same folder as the script:

```
2026-12-10 14:32:05 | Free Disk: 34.5% | Folder Size: 8.2 GB
```

## Testing

Manual testing:

1. Create a test folder with a few files of known sizes (for example, a 10 KB `.txt`, a small `.txt`, and a `.jpg` inside a subfolder).
2. Run the script and enter the test folder's path.
3. Check that:
   - the extension counts match the files you created,
   - the largest file is the one you expect,
   - the folder size roughly matches what your file explorer shows.
4. Enter a folder that doesn't exist and confirm the program prints an error and stops.
5. Run it twice and check that `health_log.txt` has two new lines.

## Project Structure

```
computer-health-monitor/
├── week1.py            # main script
├── health_log.txt      # created automatically on first run
└── README.md
```

## Limitations

- Scanning very large folders can take a while, since every file is read.
- Folder size is the sum of file sizes, not the space actually allocated on disk.
- Disk stats are for the whole drive that holds the folder, not just the folder itself.

## License

No license has been chosen yet.


# Week 2 : System Health Monitor

A small Python monitoring tool. Each check is a class that returns a clear **OK**, **WARN** or **FAIL** result. Thresholds live in a JSON config file, so you can change them without touching the code.

## Features

- Class-based checks that all share one `run()` method
- Every check returns the same shape: `{name, status, detail}`
- Thresholds and folders set in `config.json`
- Coloured terminal output (green = OK, yellow = WARN, red = FAIL)
- Run history saved to `history.json` (last 50 runs only)
- `--summary` option that shows how many times each check failed

## Checks

| Check | What it does |
|-------|--------------|
| `DiskSpaceCheck` | Warns or fails when free disk space drops below a percentage |
| `FolderSizeCheck` | Warns or fails when a folder grows past a size in MB |
| `LargeFileCheck` | Finds the largest file in a folder and checks it against limits |
| `FileAgeCheck` | Warns if a folder has no files newer than N days (good for backups) |

## Requirements

- Python 3.8+
- No external libraries

## Usage

Run all checks:

    python week2.py

Show failure counts from past runs:

    python week2.py --summary

On first run, a default `config.json` is created automatically.

## Configuration

Edit `config.json`:

    {
      "history_limit": 50,
      "checks": [
        {"type": "disk", "path": ".", "warn_free_percent": 20, "fail_free_percent": 10},
        {"type": "folder_size", "folder": "./data", "warn_mb": 500, "fail_mb": 1000},
        {"type": "large_file", "folder": "./data", "warn_mb": 50, "fail_mb": 200},
        {"type": "file_age", "folder": "./backups", "max_age_days": 7}
      ]
    }

Tip: set an impossible threshold (e.g. `"fail_free_percent": 100`) to see a check show FAIL.

## Example Output

    [FAIL] Disk space (.): 4.0% free (warn<20%, fail<10%)
    [OK  ] Folder size (.): 0.0 MB (warn>500, fail>1000)
    [OK  ] Large files (.): largest 0.0 MB: ./config.json
    [OK  ] File age (.): newest file is 0.0 days old (max 7)

## Adding a New Check

1. Write a class that extends `Check` and implements `run()`.
2. Add one line to the `CHECK_TYPES` dictionary.
3. Add an entry for it in `config.json`.

The main loop never needs to change.

## Project Structure

    week2.py       # checks, config loading, history, CLI
    config.json    # thresholds and folders to watch
    history.json   # last 50 runs (auto-generated)

## Notes

- ANSI colours work in most terminals. On Windows, use Windows Terminal (the script also calls `os.system('')` to enable colours).
- `history.json` never grows beyond the limit set in `history_limit`.

Week 3 : Website Uptime Monitor

A small Python script that checks whether a list of websites is up, how fast they respond, and whether the page actually contains what you expect. Every check is logged to a CSV file, and a built-in report summarises uptime per site.

## Features

- Checks each URL once per run and prints a one-line result
- Classifies each check as `OK`, `WARN` (slow) or `FAIL`
- Optional content check: fails if an expected word is missing from the page
- Handles timeouts, DNS/connection errors and bad HTTP status codes without crashing
- Appends results to `uptime.csv` (header written automatically)
- `--report` prints checks, uptime % and average response time per site

## Requirements

- Python 3.8+
- [`requests`](https://requests.readthedocs.io): `pip install requests`

## Files

| File | Purpose |
|---|---|
| `week3.py` | The monitor and report script |
| `config.json` | Sites to check and thresholds |
| `uptime.csv` | Results log, created on first run |

## Configuration

Edit `config.json`:

```json
{
  "timeout_seconds": 5,
  "slow_ms": 1000,
  "sites": [
    {"url": "https://example.com", "expect": "Example Domain"},
    {"url": "https://this-site-does-not-exist-12345.invalid"}
  ]
}
```

- `timeout_seconds`: give up on a request after this long
- `slow_ms`: responses slower than this are flagged `WARN`
- `sites[].url`: the address to check
- `sites[].expect` (optional): text that must appear on the page, case-insensitive

## Usage

Run all checks:

```bash
python week3.py
```

Example output:

```
[OK  ] https://www.python.org - 200 in 316 ms
[FAIL] https://www.wikipedia.org - bad status 403 Forbidden
[FAIL] https://this-site-does-not-exist-12345.invalid - could not connect (bad address, DNS or network down)
```

Show the summary report from `uptime.csv`:

```bash
python week3.py --report
```

```
URL                                                Checks   Uptime   Avg ms
https://example.com                                     2    100.0%      978
https://www.wikipedia.org                               2      0.0%      419
```

## How statuses work

| Status | Meaning |
|---|---|
| `OK` | 2xx response, expected text found (if set), within `slow_ms` |
| `WARN` | Site is up but slower than `slow_ms` |
| `FAIL` | Timeout, connection error, non-2xx status, or expected text missing |

`WARN` counts as up in the uptime percentage; `FAIL` does not.

## CSV format

`uptime.csv` columns: `time`, `url`, `status_code`, `response_ms`, `status`. The human-readable `detail` message is shown in the console only and is not saved.

## Notes

- The last site in the sample config is deliberately invalid, so you can see a `FAIL` case.
- Some sites (Wikipedia in the sample data) return `403` to the default `requests` user agent. Adding a `User-Agent` header would likely fix this.
- To monitor continuously, run the script on a schedule with cron (Linux/macOS) or Task Scheduler (Windows).

Week 4 : PySentinel

A small Python website monitor. It checks a list of sites on a timer, raises an alert when one stays broken, logs every result to CSV, and publishes a self-refreshing HTML status page.

## Features

- **Checks**: response status, response time, and an optional "expected text" check per site
- **Watch mode**: runs all checks in a loop every N seconds and stops cleanly on Ctrl+C
- **Smart alerts**: a site must fail 2 times in a row before an alert fires (one blip is ignored), and a `RECOVERED` message follows when it is healthy again
- **Alert log**: alerts print to the terminal and append to `alerts.log`
- **Status page**: `status.html` is rewritten after every round (green OK, amber WARN, red FAIL), reloads itself, and opens in your browser on the first round
- **History and report**: every check is appended to `uptime.csv`; `report` shows uptime % and average response time per site

## Setup

Requires Python 3.8+.

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py                    # run every check once
python main.py watch --every 60   # check every 60 seconds until Ctrl+C
python main.py report             # uptime summary from uptime.csv
```

Extra `watch` options:

| Option | Purpose |
|---|---|
| `--every N` | Seconds between rounds (default 60) |
| `--rounds N` | Stop after N rounds (handy for demos) |
| `--no-browser` | Don't open `status.html` automatically |

Example alert output:

```
2026-12-19T18:44:00 ALERT https://example.invalid failed 2 times in a row: could not connect (bad address, DNS or network down)
2026-12-19T18:46:00 RECOVERED https://example.invalid is OK again (200 in 312 ms)
```

<!-- Add your screenshots here:
![Terminal](docs/terminal.png)
![Status page](docs/status.png)
-->

## Configuration

Edit `config.json`:

```json
{
  "timeout_seconds": 5,
  "slow_ms": 1000,
  "alert_after": 2,
  "sites": [
    {"url": "https://example.com", "expect": "Example Domain"},
    {"url": "https://this-site-does-not-exist-12345.invalid"}
  ]
}
```

| Key | Meaning | Default |
|---|---|---|
| `timeout_seconds` | Give up on a request after this long | 5 |
| `slow_ms` | Responses slower than this are `WARN` | 1000 |
| `alert_after` | Consecutive failures before an alert | 2 |
| `sites[].url` | Address to check | required |
| `sites[].expect` | Text that must appear on the page (case-insensitive) | none |

## Statuses

| Status | Meaning |
|---|---|
| `OK` | 2xx response, expected text found, within `slow_ms` |
| `WARN` | Up but slower than `slow_ms` (counts as up) |
| `FAIL` | Timeout, connection error, non-2xx status, or expected text missing |

Only `FAIL` counts toward alerts. The `uptime.csv` columns are `time, url, status_code, response_ms, status`.

## Running the tests

```bash
pip install pytest
pytest main.py
```

The tests live at the bottom of `main.py` and cover the status thresholds, the alert counter, the uptime maths, the status page, and `WebsiteCheck` failures. `requests.get` is faked with `unittest.mock.patch`, so no test touches the internet.

## Project layout

```
main.py           monitor, alerts, report, status page and tests (one file)
config.json       sites and thresholds
uptime.csv        results history (created on first run)
alerts.log        alert history (created on first alert)
status.html       latest status page (rewritten each round)
```

## Notes

- Some sites (Wikipedia in the sample data) return `403` to the default `requests` user agent, so they show as `FAIL`. Adding a `User-Agent` header in `WebsiteCheck.run` would likely fix that.
