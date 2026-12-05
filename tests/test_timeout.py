"""Timeout por caso no ``TestLab.run()`` (issue #9)."""

from __future__ import annotations

import asyncio
import time

import pytest

from pygrit.test_lab.lab import TestLab, TestTimeoutError, timeout_from_env


def _slow_sync(seconds: float = 1.0):
    def case():
        time.sleep(seconds)

    return case


def _hanging_async():
    async def case():
        await asyncio.Event().wait()

    return case


def test_sync_case_that_hangs_is_failed_and_does_not_block(monkeypatch):
    lab = TestLab([_slow_sync()], timeout=0.05)
    started = time.monotonic()
    summary = lab.run()
    elapsed = time.monotonic() - started

    assert elapsed < 0.5, "run() should return once the timeout expires"
    assert summary.failed == 1
    error = summary.failures[0].error
    assert isinstance(error, TestTimeoutError)
    assert error.name == "case"
    assert "timeout" in str(error)


def test_async_case_that_hangs_is_failed():
    lab = TestLab([_hanging_async()], timeout=0.05)
    summary = lab.run()
    assert summary.failed == 1
    assert isinstance(summary.failures[0].error, TestTimeoutError)


def test_run_continues_after_a_timed_out_case():
    lab = TestLab([_hanging_async(), _slow_sync()], timeout=0.05)

    def after():
        return None

    lab.cases.append(after)
    summary = lab.run()

    names = [failure.name for failure in summary.failures]
    assert names == ["case", "case"]
    assert summary.passed == 1
    assert summary.failed == 2


def test_no_timeout_keeps_the_historical_behaviour():
    lab = TestLab([_slow_sync(0.1)])
    assert lab.timeout is None
    summary = lab.run()
    assert (summary.passed, summary.failed) == (1, 0)


def test_timeout_can_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("PYGRIT_TIMEOUT", "2.5")
    assert TestLab().timeout == 2.5
    assert timeout_from_env() == 2.5


@pytest.mark.parametrize("raw", ["", "abc", "0", "-1"])
def test_invalid_or_non_positive_env_falls_back(monkeypatch, raw):
    monkeypatch.setenv("PYGRIT_TIMEOUT", raw)
    assert TestLab().timeout is None
    assert TestLab(timeout=1.0).timeout == 1.0


def test_ordinary_failure_still_reports_the_original_error():
    def boom():
        raise ValueError("original")

    summary = TestLab([boom], timeout=1.0).run()
    assert summary.failed == 1
    assert isinstance(summary.failures[0].error, ValueError)
