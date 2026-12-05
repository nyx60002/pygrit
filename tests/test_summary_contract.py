"""Contrato público de ``Summary`` (issue #16).

``passed``/``failed``/``failures`` são derivados de ``results``; antes a
assinatura os aceitava e ``__post_init__`` os zerava em silêncio.
"""

from __future__ import annotations

import pytest

from pygrit.test_lab.lab import Summary


def test_passed_failed_and_failures_are_derived():
    summary = Summary(
        [
            {"name": "a", "ok": True},
            {"name": "b", "ok": False, "error": ValueError("x")},
        ]
    )
    assert summary.passed == 1
    assert summary.failed == 1
    assert [failure.name for failure in summary.failures] == ["b"]
    assert summary.exit_code == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"passed": 5},
        {"failed": 3},
        {"failures": []},
        {"passed": 5, "failed": 3},
    ],
)
def test_derived_fields_cannot_be_passed(kwargs):
    with pytest.raises(TypeError):
        Summary([], **kwargs)


def test_results_without_ok_key_raise_a_clear_error():
    with pytest.raises(ValueError) as info:
        Summary([{"name": "a"}, {"name": "b", "ok": True}])
    message = str(info.value)
    assert "ok" in message
    assert "[0]" in message


def test_empty_summary_is_zero():
    summary = Summary([])
    assert (summary.passed, summary.failed, summary.failures) == (0, 0, [])
    assert summary.exit_code == 0
