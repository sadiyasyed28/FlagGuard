"""Unit tests for flagguard.cli."""

from pathlib import Path
from unittest.mock import MagicMock, patch

from flagguard.cli import main
from flagguard.flagsmith_client import (
    ExperimentResult,
    FlagsmithNotFoundError,
    FlagState,
    VariantOption,
)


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


def test_cli_read_only_audit(tmp_path: Path):
    client = MagicMock()
    client.get_flag_state.return_value = _state("Production", enabled=False)
    client.get_experiment_results.return_value = ExperimentResult(
        feature="checkout_v2_3",
        environment="Production",
        available=False,
        status="NO_DATA",
        note="No experiment data found",
    )
    code = main(
        ["Audit checkout_v2_3 in production", "--reports-dir", str(tmp_path), "--json"],
        client=client,
    )
    assert code == 0
    assert len(list(tmp_path.glob("audit_*.json"))) == 1


def test_cli_blocked_returns_exit_1(tmp_path: Path):
    client = MagicMock()
    client.get_flag_state.side_effect = FlagsmithNotFoundError("not found")
    code = main(
        ["Prepare missing_flag for production", "--reports-dir", str(tmp_path)],
        client=client,
    )
    assert code == 1


def test_cli_ambiguous_returns_exit_2(tmp_path: Path):
    client = MagicMock()
    code = main(["Deploy everything", "--reports-dir", str(tmp_path)], client=client)
    assert code == 2


def test_cli_apply_rejected_approval_performs_no_write(tmp_path: Path):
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
    with patch("builtins.input", return_value="no"):
        code = main(
            ["Prepare checkout_v2_3 for production", "--apply", "--reports-dir", str(tmp_path)],
            client=client,
        )
    assert code == 0
    client.enable_flag.assert_not_called()

