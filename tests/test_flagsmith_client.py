"""Unit tests for flagguard.flagsmith_client (mocked subprocess & API)."""

import json
import subprocess
from unittest.mock import MagicMock, patch

import pytest

from flagguard.flagsmith_client import (
    FlagsmithAuthError,
    FlagsmithClient,
    FlagsmithNotFoundError,
    FlagsmithTimeoutError,
    InvalidEnvironmentError,
    redact_secrets,
)


def test_redact_secrets():
    text = 'Authorization: Api-Key secret_abc123 "api_key": "env_key_999" FLAGSMITH_API_KEY=tok_xyz'
    redacted = redact_secrets(text, extra_secrets=["extra_secret_42"])
    assert "secret_abc123" not in redacted
    assert "env_key_999" not in redacted
    assert "tok_xyz" not in redacted
    assert redacted.count("[REDACTED]") == 3
    assert "extra_secret_42" not in redact_secrets("key=extra_secret_42", extra_secrets=["extra_secret_42"])


def test_get_flag_state_success():
    client = FlagsmithClient(project="56860", cli_path="flagsmith")
    envs_json = json.dumps([
        {"id": 121650, "name": "Development", "api_key": "dev_secret_key", "project": 56860},
        {"id": 121651, "name": "Production", "api_key": "prod_secret_key", "project": 56860},
    ])
    flag_json = json.dumps({
        "feature": "checkout_v2_3",
        "type": "multivariate",
        "description": "demo",
        "enabled": True,
        "value": "control",
        "variants": [{"id": 38380, "key": "one_click_checkout", "value": "one_click_checkout", "weight": 50}],
    })
    feat_json = json.dumps({"id": 307743, "name": "checkout_v2_3"})

    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout=envs_json, stderr=""),
            MagicMock(returncode=0, stdout=flag_json, stderr=""),
            MagicMock(returncode=0, stdout=feat_json, stderr=""),
        ]
        state = client.get_flag_state("checkout_v2_3", "development")

    assert state.feature == "checkout_v2_3"
    assert state.feature_id == 307743
    assert state.environment == "Development"
    assert state.enabled is True
    assert state.value == "control"
    assert len(state.variants) == 1
    assert state.variants[0].key == "one_click_checkout"
    assert state.variants[0].weight == 50.0


def test_invalid_environment_raises():
    client = FlagsmithClient(project="56860", cli_path="flagsmith")
    envs_json = json.dumps([{"id": 121651, "name": "Production", "api_key": "prod_secret_key"}])
    with patch("subprocess.run", return_value=MagicMock(returncode=0, stdout=envs_json, stderr="")):
        with pytest.raises(InvalidEnvironmentError):
            client.resolve_environment("nonexistent")


def test_auth_error_and_timeout_and_secret_redaction():
    client = FlagsmithClient(project="56860", api_key="", cli_path="flagsmith")
    client._known_secrets.append("super_secret_token")
    with patch(
        "subprocess.run",
        return_value=MagicMock(returncode=1, stdout="", stderr="Error: not logged in super_secret_token"),
    ):
        with pytest.raises(FlagsmithAuthError) as exc_info:
            client.list_projects()
        assert "super_secret_token" not in str(exc_info.value)

    with patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="flagsmith", timeout=20)):
        with pytest.raises(FlagsmithTimeoutError):
            client.list_projects()


def test_missing_flag_raises_not_found():
    client = FlagsmithClient(project="56860", cli_path="flagsmith")
    envs_json = json.dumps([{"id": 121651, "name": "Production", "api_key": "prod_secret_key"}])
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout=envs_json, stderr=""),
            MagicMock(returncode=1, stdout="", stderr="404 feature not found"),
        ]
        with pytest.raises(FlagsmithNotFoundError):
            client.get_flag_state("does_not_exist", "production")


def test_experiment_no_data_returns_unavailable():
    client = FlagsmithClient(project="56860", cli_path="flagsmith")
    envs_json = json.dumps([{"id": 121651, "name": "Production", "api_key": "prod_secret_key"}])
    exp_json = json.dumps({
        "feature": "307743",
        "variants": [],
        "statistics": {"winner": None, "recommendation": "No experiment data found", "chance_to_win": {}},
    })
    with patch("subprocess.run") as mock_run:
        mock_run.side_effect = [
            MagicMock(returncode=0, stdout=envs_json, stderr=""),
            MagicMock(returncode=0, stdout=exp_json, stderr=""),
        ]
        exp = client.get_experiment_results("checkout_v2_3", "production", feature_id=307743)
    assert exp.available is False
    assert exp.status == "NO_DATA"
    assert exp.winner is None
