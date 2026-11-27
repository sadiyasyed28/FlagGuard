"""Unit tests for flagguard.checks."""

from unittest.mock import MagicMock

from flagguard.checks import (
    CHECK_EXISTENCE,
    CHECK_EXPERIMENT,
    CHECK_PARITY,
    CHECK_RELEASE_CONTEXT,
    CheckStatus,
    check_environment_parity,
    check_experiment_and_variants,
    check_release_context,
    run_checks,
)
from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithNotFoundError,
    FlagState,
    InvalidEnvironmentError,
    VariantOption,
)
from flagguard.parser import OperationType


def _make_state(env: str, enabled: bool, value: str = "control", weight: float = 50.0) -> FlagState:
    return FlagState(
        feature="checkout_v2_3",
        feature_id=307743,
        environment=env,
        type="multivariate",
        enabled=enabled,
        value=value,
        variants=[VariantOption(id=38380, key="one_click_checkout", value="one_click_checkout", weight=weight)],
    )


def test_run_checks_stops_early_on_missing_flag():
    client = MagicMock()
    client.get_flag_state.side_effect = FlagsmithNotFoundError("Flag 'nope' not found")
    results = run_checks("nope", "production", client, project="56860", source_env="development")
    assert len(results) == 1
    assert results[0].name == CHECK_EXISTENCE
    assert results[0].status == CheckStatus.FAIL
    assert results[0].critical is True
    client.get_experiment_results.assert_not_called()


def test_run_checks_stops_early_on_invalid_environment():
    client = MagicMock()
    client.get_flag_state.side_effect = InvalidEnvironmentError("Environment 'bad_env' not found")
    results = run_checks("checkout_v2_3", "bad_env", client, project="56860")
    assert len(results) == 1
    assert results[0].status == CheckStatus.FAIL
    assert results[0].critical is True


def test_environment_parity_exact_differences():
    dev = _make_state("Development", enabled=True, value="control", weight=50.0)
    prod = _make_state("Production", enabled=False, value='"control"', weight=25.0)
    res = check_environment_parity(dev, prod, operation=OperationType.PREPARE_RELEASE)
    assert res.name == CHECK_PARITY
    assert res.status == CheckStatus.WARN
    diff_fields = {d["field"] for d in res.evidence["differences"]}
    assert diff_fields == {"enabled", "value", "variants"}


def test_experiment_unavailable_falls_back_to_unknown_with_variants():
    prod = _make_state("Production", enabled=False)
    exp = ExperimentResult(
        feature="checkout_v2_3",
        environment="Production",
        available=False,
        status="NO_DATA",
        note="No experiment data found",
    )
    res = check_experiment_and_variants(prod, exp, operation=OperationType.PREPARE_RELEASE)
    assert res.name == CHECK_EXPERIMENT
    assert res.status == CheckStatus.UNKNOWN
    assert res.evidence["variants"][0]["key"] == "one_click_checkout"
    assert res.evidence["variants"][0]["weight"] == 50.0


def test_optional_release_context():
    skipped = check_release_context(None)
    assert skipped.name == CHECK_RELEASE_CONTEXT
    assert skipped.status == CheckStatus.SKIP

    unmet = check_release_context(["needs QA sign-off"], unmet_conditions=["needs QA sign-off"])
    assert unmet.status == CheckStatus.WARN
    assert unmet.evidence["unmet"] == ["needs QA sign-off"]

