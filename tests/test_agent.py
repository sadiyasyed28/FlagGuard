"""Unit tests for flagguard.agent."""

from unittest.mock import MagicMock

from flagguard.agent import run_agent
from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithNotFoundError,
    FlagState,
    VariantOption,
)
from flagguard.verdict import Verdict


def _state(env: str, enabled: bool) -> FlagState:
    return FlagState(
        feature="checkout_v2_3",
        feature_id=307743,
        environment=env,
        type="multivariate",
        enabled=enabled,
        value="control",
        variants=[VariantOption(id=38380, key="one_click_checkout", value="one_click_checkout", weight=50)],
    )


def test_agent_ambiguous_request_makes_zero_calls():
    client = MagicMock()
    res = run_agent("Deploy everything", client, project="56860")
    assert res.needs_clarification is True
    assert res.clarification_question
    assert res.tool_calls == []
    client.get_flag_state.assert_not_called()


def test_agent_stops_early_on_missing_flag():
    client = MagicMock()
    client.get_flag_state.side_effect = FlagsmithNotFoundError("not found")
    res = run_agent("Prepare missing_flag for production", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.BLOCKED
    assert len(res.tool_calls) == 1
    assert res.proposed_action is None
    client.get_experiment_results.assert_not_called()


def test_agent_audit_uses_minimum_reads_and_no_proposal():
    client = MagicMock()
    client.get_flag_state.return_value = _state("Production", enabled=False)
    client.get_experiment_results.return_value = ExperimentResult(
        feature="checkout_v2_3",
        environment="Production",
        available=False,
        status="NO_DATA",
        note="No experiment data found",
    )
    res = run_agent("Audit checkout_v2_3 in production", client, project="56860")
    assert client.get_flag_state.call_count == 1
    assert res.proposed_action is None
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.REVIEW_REQUIRED


def test_agent_prepare_release_fetches_source_and_builds_plans():
    client = MagicMock()
    client.get_flag_state.side_effect = [
        _state("Production", enabled=False),
        _state("Development", enabled=True),
    ]
    client.get_experiment_results.return_value = ExperimentResult(
        feature="checkout_v2_3",
        environment="Production",
        available=False,
        status="NO_DATA",
        note="No experiment data found",
    )
    res = run_agent("Prepare checkout_v2_3 for production", client, project="56860")
    assert client.get_flag_state.call_count == 2
    assert res.proposed_action is not None
    assert res.proposed_action.action_type == "enable"
    assert res.rollout_plan is not None
    assert res.rollback_plan is not None

