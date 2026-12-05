"""Tests do pygrit — framework de test-lab, zero dependências de tempo de execução.

Roda com pytest (dev-only):  python -m pytest tests -q
"""

from __future__ import annotations

from pygrit.all_tests import discover
from pygrit.test_lab.lab import Summary, TestLab


# --------------------------------------------------------------------------- #
# TestLab (execução)
# --------------------------------------------------------------------------- #
def test_pass_ok_returns_exit_zero():
    lab = TestLab()
    lab.add(lambda: None)  # teste que passa
    summary = lab.run()

    assert summary.passed == 1
    assert summary.failed == 0
    assert summary.exit_code == 0
    assert "1 passed" in summary.text


def test_fails_counts_error_and_exit_one():
    def raise_error() -> None:
        raise ValueError("boom")

    lab = TestLab()
    lab.add(raise_error)
    summary = lab.run()

    assert summary.passed == 0
    assert summary.failed == 1
    assert summary.exit_code == 1
    assert summary.failures[0].name == "raise_error"
    assert isinstance(summary.failures[0].error, ValueError)


def test_report_lists_each_case_and_fails():
    class FailureCase:
        def __call__(self) -> None:  # pragma: no cover - executed
            raise AssertionError("x failed")

    lab = TestLab()
    lab.add(lambda: None)
    lab.add(FailureCase())
    summary = lab.run()

    assert "1 passed" in summary.text
    assert "1 failed" in summary.text
    assert len(summary.failures) == 1
    assert summary.failures[0].name == "FailureCase"


# --------------------------------------------------------------------------- #
# all_tests (descoberta automática)
# --------------------------------------------------------------------------- #
def test_discovers_test_functions_in_test_modules(tmp_path):
    (tmp_path / "test_foo.py").write_text(
        "def test_bar() -> None:\n    assert True\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    assert len(cases) == 1
    assert cases[0].__name__ == "test_bar"


def test_ignores_non_test_modules(tmp_path):
    (tmp_path / "helper.py").write_text(
        "def not_a_test() -> None:\n    pass\n", encoding="utf-8"
    )

    cases = discover(root=tmp_path)

    assert len(cases) == 0


def test_summary_preserves_caller_fields_when_results_empty():
    import pytest
    from pygrit.test_lab.lab import Failure, Summary

    err = AssertionError("boom")
    s = Summary([], passed=5, failed=1, failures=[Failure("case_x", err)])
    assert s.passed == 5
    assert s.failed == 1
    assert len(s.failures) == 1
    assert s.exit_code == 1

    with pytest.raises(ValueError, match="ok"):
        Summary([{"name": "bad"}])
