from datetime import datetime, timedelta, timezone
from parser import parse_line, read_logs

import pytest


def test_parse_valid():
    line = '127.0.0.1 - frank [10/Oct/2000:13:55:36 -0700] "GET /apache_pb.gif HTTP/1.0" 200 2326'
    result = parse_line(line)
    assert result["ip"] == "127.0.0.1"
    assert result["status"] == 200
    assert result["size"] == 2326


def test_parse_missing_size():
    line = '198.51.100.7 - jane [30/Jun/2024:18:30:22 +0200] "GET /report.pdf HTTP/1.1" 404 -'
    result = parse_line(line)
    assert result["size"] is None


def test_parse_garbage():
    assert parse_line("this is nonsense") is None


@pytest.mark.parametrize(
    "timestamp, size",
    [
        ("31/Feb/2024:12:00:00 +0000", "5"),
        ("01/Jan/2024:12:00:00 +0560", "5"),
        ("01/Jan/2024:12:00:00 +2400", "5"),
        ("01/Jan/2024:12:00:00 0530", "5"),
        ("01/Jan/2024:12:00:00 -07", "5"),
        ("01/Jan/0001:00:00:00 +0100", "5"),
        ("01/Jan/2024:12:00:00 +0000", "12kb"),
        ("01/Jan/2024:12:00:00 +0000", "-2"),
    ],
)
def test_parse_malformed_fields(timestamp, size):
    line = f'192.0.2.1 - - [{timestamp}] "GET / HTTP/1.1" 200 {size}'
    assert parse_line(line) is None


def test_read_logs_continues_after_bad_record(tmp_path, capsys):
    path = tmp_path / "access.log"
    path.write_text(
        '192.0.2.1 - - [01/Jan/2025:00:15:00 +0545] "GET /first HTTP/1.1" 200 12\n'
        '192.0.2.2 - - [31/Feb/2025:01:00:00 +0000] "GET /bad HTTP/1.1" 200 4\n'
        '192.0.2.3 - - [01/Jan/2025:02:00:00] "GET /last HTTP/1.1" 404 -\n'
    )

    first, last = read_logs(path)

    assert [first["url"], last["url"]] == ["/first", "/last"]
    assert first["timezone_offset"] == "+0545"
    assert first["timestamp_local"].utcoffset() == timedelta(hours=5, minutes=45)
    assert first["timestamp_utc"] == datetime(2024, 12, 31, 18, 30, tzinfo=timezone.utc)
    assert last["timezone_offset"] == "+0000"
    assert last["timestamp"] == datetime(2025, 1, 1, 2, tzinfo=timezone.utc)
    assert last["size"] is None
    assert capsys.readouterr().err.count("Failed to parse:") == 1
