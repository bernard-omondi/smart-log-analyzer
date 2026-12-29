import re
import sys
from datetime import datetime, timezone

# Apache combined log format
LOG_PATTERN = re.compile(
    r"(?P<ip>\S+) \S+ \S+ \[(?P<timestamp>[^\]]+)\] "
    r'"(?P<method>\S+) (?P<url>\S+) \S+" '
    r"(?P<status>\d{3}) (?P<size>[0-9]+|-)(?=\s|$)"
)


def parse_line(line):
    """Parse one log line into a dict, or return None for a malformed record."""
    match = LOG_PATTERN.match(line)
    if not match:
        return None

    data = match.groupdict()

    # Apache uses signed HHMM offsets. Keep the UTC default for logs without one.
    timestamp = data["timestamp"].split()
    if len(timestamp) not in (1, 2):
        return None
    tz_part = timestamp[1] if len(timestamp) == 2 else "+0000"
    if not re.fullmatch(r"[+-][0-9]{4}", tz_part):
        return None

    try:
        dt_local = datetime.strptime(
            f"{timestamp[0]} {tz_part}", "%d/%b/%Y:%H:%M:%S %z"
        )
        dt_utc = dt_local.astimezone(timezone.utc)
        data["status"] = int(data["status"])
        data["size"] = int(data["size"]) if data["size"] != "-" else None
    except (ValueError, OverflowError):
        # Let read_logs report this line and continue with the next record.
        return None

    data["timestamp_local"] = dt_local
    data["timestamp_utc"] = dt_utc
    data["timezone_offset"] = tz_part
    data["timestamp"] = dt_utc  # backward compatibility

    return data


def read_logs(filepath):
    """Generator that yields parsed lines one by one."""
    with open(filepath, "r") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parsed = parse_line(line)
            if parsed:
                yield parsed
            else:
                print(f"Failed to parse: {line[:50]}...", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for entry in read_logs(sys.argv[1]):
            print(f"IP: {entry['ip']}")
            print(f"  Local: {entry['timestamp_local']}")
            print(f"  UTC:   {entry['timestamp_utc']}")
            print(f"  Offset: {entry['timezone_offset']}")
            print(
                f"  {entry['method']} {entry['url']} → {entry['status']} ({entry['size']} bytes)"
            )
            print()
    else:
        print("Usage: python -m src.parser sample.log")
