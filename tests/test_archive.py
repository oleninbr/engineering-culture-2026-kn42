"""Вікно звернень після оновлення: дія з постмортему 2026-12-19."""

import pytest

from app import archive


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    fake = FakeClock()
    monkeypatch.setattr(archive.time, "monotonic", fake)
    return fake


def test_window_survives_rotation(clock):
    window = archive.RecentWindow()
    clock.now += archive.WINDOW_SECONDS + 1

    results = [window.observe(5) for _ in range(9)]

    assert results[2::3] == [5.0, 5.0, 5.0]


def test_window_rotates_once_per_period_not_on_every_call(clock):
    window = archive.RecentWindow()
    window.observe(100)
    window.observe(100)
    assert window.observe(100) == 100.0

    clock.now += archive.WINDOW_SECONDS + 1
    window.observe(2)
    window.observe(4)

    assert window.observe(0) == 3.0


def test_empty_window_gives_no_average(clock):
    window = archive.RecentWindow()
    window.observe(1)
    window.observe(1)
    clock.now += archive.WINDOW_SECONDS + 1

    assert window.observe(1) is None
