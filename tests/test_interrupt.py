"""``TestLab.run()`` não pode engolir ``KeyboardInterrupt``/``SystemExit`` (#11)."""

from __future__ import annotations

import pytest

from pygrit.test_lab.lab import Summary, TestLab


def _case_raising(exc: BaseException):
    def case():
        raise exc

    return case


def test_keyboard_interrupt_propagates():
    lab = TestLab([_case_raising(KeyboardInterrupt())])
    with pytest.raises(KeyboardInterrupt):
        lab.run()


def test_system_exit_propagates_with_its_code():
    lab = TestLab([_case_raising(SystemExit(2))])
    with pytest.raises(SystemExit) as info:
        lab.run()
    assert info.value.code == 2


def test_ordinary_exception_is_counted_as_a_failure():
    lab = TestLab([_case_raising(ValueError("boom"))])
    summary = lab.run()
    assert isinstance(summary, Summary)
    assert summary.passed == 0
    assert summary.failed == 1
    assert isinstance(summary.failures[0].error, ValueError)


def test_cases_before_the_interrupt_still_ran():
    """A interrupção propaga, mas não corrompe os resultados já coletados."""
    ran: list[int] = []

    def first():
        ran.append(1)

    def second():
        ran.append(2)
        raise KeyboardInterrupt()

    lab = TestLab([first, second])
    with pytest.raises(KeyboardInterrupt):
        lab.run()
    assert ran == [1, 2]
