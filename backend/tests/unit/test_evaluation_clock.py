"""The evaluation clock must not turn a long provider wait into closing time."""

from datetime import UTC, datetime, time, timedelta

from evaluation import local_server


def test_evaluation_clock_stops_advancing_after_three_hours(monkeypatch) -> None:
    started = datetime(2026, 12, 25, 4, 0, tzinfo=UTC)
    current = started
    monkeypatch.setattr(local_server, "utc_now", lambda: current)
    server = object.__new__(local_server.LocalServer)
    server.at = time(13)
    server.restart_clock()

    assert server.now() == datetime(2026, 12, 25, 7, 30, tzinfo=UTC)
    current += timedelta(hours=2)
    assert server.now() == datetime(2026, 12, 25, 9, 30, tzinfo=UTC)
    current += timedelta(hours=10)
    assert server.now() == datetime(2026, 12, 25, 10, 30, tzinfo=UTC)

    server.restart_clock()
    assert server.now() == datetime(2026, 12, 25, 7, 30, tzinfo=UTC)
