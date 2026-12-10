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
