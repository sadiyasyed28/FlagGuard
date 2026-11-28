"""Regression tests for operation-aware safety checks and verdict policy."""

from unittest.mock import MagicMock

from flagguard.agent import run_agent
from flagguard.checks import CHECK_EXISTENCE, CHECK_PARITY, CheckStatus
from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithError,
    FlagsmithNotFoundError,
    FlagState,
    VariantOption,
)
from flagguard.verdict import Verdict


def _std_state(env: str, enabled: bool = True, value: str = "v1") -> FlagState:
    return FlagState(
        feature="welcome_banner",
        feature_id=101,
        environment=env,
        type="standard",
        enabled=enabled,
        value=value,
        variants=[],
    )


def _mv_state(env: str, enabled: bool = False, value: str = "control") -> FlagState:
    return FlagState(
        feature="checkout_v2_3",
        feature_id=307743,
        environment=env,
        type="multivariate",
        enabled=enabled,
        value=value,
        variants=[VariantOption(id=38380, key="one_click_checkout", value="one_click_checkout", weight=50.0)],
    )


def test_audit_no_source_env_standard_flag_is_ready():
    client = MagicMock()
    client.get_flag_state.return_value = _std_state("Production")
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Audit welcome_banner in production", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.READY
    assert client.get_flag_state.call_count == 1
    parity = next(c for c in res.checks if c.name == CHECK_PARITY)
    assert parity.status == CheckStatus.SKIP
    assert parity.human_review_required is False


def test_audit_missing_flag_is_blocked():
    client = MagicMock()
    client.get_flag_state.side_effect = FlagsmithNotFoundError("Flag 'missing_flag' not found")
    res = run_agent("Audit missing_flag in production", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.BLOCKED
    assert len(res.checks) == 1
    assert "missing_flag" in res.checks[0].explanation
    client.get_experiment_results.assert_not_called()


def test_compare_matching_environments_is_ready():
    client = MagicMock()
    client.get_flag_state.side_effect = [_std_state("Production"), _std_state("Development")]
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Compare development and production for welcome_banner", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.READY
    assert res.proposed_action is None


def test_compare_differing_environments_is_review_required():
    client = MagicMock()
    client.get_flag_state.side_effect = [_std_state("Production", enabled=False), _std_state("Development", enabled=True)]
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Compare development and production for welcome_banner", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.REVIEW_REQUIRED
    parity = next(c for c in res.checks if c.name == CHECK_PARITY)
    assert parity.status == CheckStatus.WARN
    assert parity.evidence["differences"][0]["field"] == "enabled"


def test_compare_missing_source_data_is_not_ready():
    client = MagicMock()
    client.get_flag_state.side_effect = [_std_state("Production"), FlagsmithError("source env timeout")]
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Compare development and production for welcome_banner", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.REVIEW_REQUIRED
    parity = next(c for c in res.checks if c.name == CHECK_PARITY)
    assert parity.status == CheckStatus.SKIP
    assert parity.human_review_required is True
    assert "source env timeout" in parity.explanation


def test_prepare_release_missing_parity_data_is_not_ready():
    client = MagicMock()
    client.get_flag_state.side_effect = [_std_state("Production", enabled=False), FlagsmithError("staging unavailable")]
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Prepare welcome_banner for production", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.REVIEW_REQUIRED


def test_rollback_without_source_env_does_not_require_parity():
    client = MagicMock()
    client.get_flag_state.return_value = _std_state("Production", enabled=True)
    client.get_experiment_results.return_value = ExperimentResult(
        feature="welcome_banner", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Prepare a rollback for welcome_banner", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.READY
    assert res.proposed_action is not None
    assert res.proposed_action.action_type == "disable"
    client.disable_flag.assert_not_called()


def test_missing_flag_vs_retrieval_error_explanations():
    client_missing = MagicMock()
    client_missing.get_flag_state.side_effect = FlagsmithNotFoundError("404 not found")
    res_missing = run_agent("Prepare nonexistent_flag for production", client_missing, project="56860")
    assert res_missing.verdict is not None
    assert res_missing.verdict.verdict == Verdict.BLOCKED
    assert "was not found" in res_missing.checks[0].explanation

    client_err = MagicMock()
    client_err.get_flag_state.side_effect = FlagsmithError("network timeout")
    res_err = run_agent("Prepare checkout_v2_3 for production", client_err, project="56860")
    assert res_err.verdict is not None
    assert res_err.verdict.verdict == Verdict.BLOCKED
    assert "Could not retrieve flag" in res_err.checks[0].explanation


def test_clarification_request_makes_zero_tool_calls():
    client = MagicMock()
    res = run_agent("Do something unclear", client, project="56860")
    assert res.needs_clarification is True
    assert res.tool_calls == []
    client.get_flag_state.assert_not_called()
    client.get_experiment_results.assert_not_called()


def test_audit_multivariate_no_experiment_still_review_required():
    client = MagicMock()
    client.get_flag_state.return_value = _mv_state("Production")
    client.get_experiment_results.return_value = ExperimentResult(
        feature="checkout_v2_3", environment="Production", available=False, status="NO_DATA"
    )
    res = run_agent("Audit checkout_v2_3 in production", client, project="56860")
    assert res.verdict is not None
    assert res.verdict.verdict == Verdict.REVIEW_REQUIRED
    assert any(c.name == CHECK_EXISTENCE and c.status == CheckStatus.PASS for c in res.checks)

