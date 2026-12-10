import heapq
import os
import shutil
from collections import Counter
from datetime import datetime

LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "health_log.txt")
GB = 1024 ** 3
UNITS = ("B", "KB", "MB", "GB", "TB")


def human_size(num_bytes: float) -> str:
    size = float(num_bytes)
    for unit in UNITS[:-1]:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} {UNITS[-1]}"


def scan_folder(path: str, top_n: int = 5):
    """Single pass over the tree: total size, extension counts, and top-N largest files."""
    total_size = 0
    extensions = Counter()
    top_heap = []  # min-heap of (size, filepath), capped at top_n

    for root, _dirs, files in os.walk(path):
        for name in files:
            filepath = os.path.join(root, name)
            try:
                size = os.path.getsize(filepath)
            except OSError:
                continue

            total_size += size
            ext = os.path.splitext(name)[1].lower() or "No extension"
            extensions[ext] += 1

            if len(top_heap) < top_n:
                heapq.heappush(top_heap, (size, filepath))
            elif size > top_heap[0][0]:
                heapq.heapreplace(top_heap, (size, filepath))

    largest = sorted(top_heap, reverse=True)
    return total_size, extensions, largest


def disk_usage_gb(path: str):
    usage = shutil.disk_usage(path)
    return usage.total / GB, usage.used / GB, usage.free / GB


def save_log(timestamp: str, free_percent: float, size: int) -> None:
    with open(LOG_FILE, "a", encoding="utf-8") as log:
        log.write(
            f"{timestamp} | Free Disk: {free_percent:.1f}% | "
            f"Folder Size: {human_size(size)}\n"
        )


def print_report(path, timestamp, total, used, free, free_percent,
                 size, largest, extensions):
    bar = "=" * 36
    print("HEALTH REPORT")
    print(f"Timestamp:      {timestamp}")
    print(f"Scanned Folder: {path}")

    print("\n--- DISK USAGE ---")
    print(f"Total Space : {total:.2f} GB")
    print(f"Used Space  : {used:.2f} GB")
    print(f"Free Space  : {free:.2f} GB")
    print(f"Free Space %: {free_percent:.1f}%")

    print("\n--- FOLDER SIZE ---")
    print(f"Total Size: {human_size(size)}")

    print("\n--- TOP 5 LARGEST FILES ---")
    if largest:
        for index, (file_size, filepath) in enumerate(largest, 1):
            print(f"{index}. {os.path.basename(filepath)}")
            print(f"   Size: {human_size(file_size)}")
            print(f"   Path: {filepath}")
    else:
        print("No accessible files found.")

    print("\n--- FILE EXTENSIONS ---")
    if extensions:
        for ext, count in extensions.most_common():
            print(f"{ext}: {count} files")
    else:
        print("No files found.")

    print(f"\n{bar}\n{'REPORT COMPLETE':^36}\n{bar}")


def main():
    print("COMPUTER HEALTH MONITOR")
    raw = input("\nEnter folder path to scan (Enter = current folder): ").strip()
    path = os.path.abspath(os.path.expanduser(raw or os.getcwd()))

    if not os.path.isdir(path):
        print("ERROR: Folder does not exist.")
        print("Please enter a valid folder path.")
        return

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    total, used, free = disk_usage_gb(path)
    if total == 0:
        print("ERROR: Could not determine disk capacity.")
        return
    free_percent = free / total * 100

    size, extensions, largest = scan_folder(path, top_n=5)

    print_report(path, timestamp, total, used, free, free_percent,
                 size, largest, extensions)

    save_log(timestamp, free_percent, size)
    print(f"\n[OK] Summary saved to {LOG_FILE}")


if __name__ == "__main__":
    main()