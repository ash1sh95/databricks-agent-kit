from pathlib import Path

import pytest

from agent_kit import EvalCase, load_dataset, score_case
from examples.workspace_insight_agent import build_agent

CASES = load_dataset(Path(__file__).parents[1] / "evals/dataset.jsonl")


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_extra_call_never_passes_shipped_cases(case):
    result = build_agent().run(case.question)
    assert not score_case(case, result.answer, result.tools_used + ["search_docs"]).passed


@pytest.mark.parametrize("value", ["$1,425.95", "$1424.956", "-$1424.95", "$1424.95 $0.00", "$14,24.95"])
def test_bad_invoice(value):
    case = EvalCase("bill", "total?", expected_usd_cents=[142495])
    assert not score_case(case, value, []).passed


def test_service_amounts_are_ordered():
    case = EvalCase("bill", "total?", expected_usd_cents=[100, 200])
    assert score_case(case, "$1.00, $2.00", []).passed
    assert not score_case(case, "$2.00, $1.00", []).passed


def test_real_gate_blocks_repeat():
    pytest.importorskip("agent_control_plane")
    from examples.gated_agent import make_hook

    gate, name = make_hook()
    assert "ControlPlaneGate" in name
    gate.check("query_billing", {})
    with pytest.raises(PermissionError, match="Duplicate"):
        gate.check("query_billing", {})
