"""``TestLab.run()`` dentro de um loop já ativo (issue #15)."""

from __future__ import annotations

import asyncio
import warnings

from pygrit.test_lab.lab import Summary, TestLab


async def _passing_case() -> None:
    return None


async def _failing_case() -> None:
    raise AssertionError("boom")


def test_run_inside_a_running_loop_awaits_the_coroutine():
    lab = TestLab([_passing_case])

    async def runner():
        return lab.run()

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        summary = asyncio.run(runner())

    assert isinstance(summary, Summary)
    assert summary.passed == 1
    assert summary.failed == 0


def test_async_failure_inside_a_running_loop_is_counted():
    lab = TestLab([_failing_case])

    async def runner():
        return lab.run()

    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        summary = asyncio.run(runner())

    assert summary.failed == 1
    assert isinstance(summary.failures[0].error, AssertionError)


def test_no_running_loop_behaviour_is_unchanged():
    lab = TestLab([_passing_case])
    summary = lab.run()
    assert summary.passed == 1
    assert summary.failed == 0
