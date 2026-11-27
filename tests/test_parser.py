"""Unit tests for flagguard.parser."""

from flagguard.parser import OperationType, parse_request


def test_parse_prepare_release():
    res = parse_request("Prepare checkout_v2 for production")
    assert res.needs_clarification is False
    assert res.flag == "checkout_v2"
    assert res.target_environment == "production"
    assert res.source_environment == "staging"
    assert res.operation == OperationType.PREPARE_RELEASE
    assert res.read_only is False


def test_parse_audit():
    res = parse_request("Audit checkout_v2_3 in production.")
    assert res.needs_clarification is False
    assert res.flag == "checkout_v2_3"
    assert res.target_environment == "production"
    assert res.operation == OperationType.AUDIT
    assert res.read_only is True


def test_parse_compare():
    res = parse_request("Compare staging and production for `checkout_v2`")
    assert res.needs_clarification is False
    assert res.flag == "checkout_v2"
    assert res.source_environment == "staging"
    assert res.target_environment == "production"
    assert res.operation == OperationType.COMPARE
    assert res.read_only is True


def test_parse_rollback():
    res = parse_request("Prepare a rollback for checkout_v2_3")
    assert res.needs_clarification is False
    assert res.flag == "checkout_v2_3"
    assert res.target_environment == "production"
    assert res.operation == OperationType.PREPARE_ROLLBACK
    assert res.read_only is False


def test_parse_ambiguous_and_invalid_requests():
    for bad in ["", "   ", "Prepare checkout_v2", "Compare staging for checkout_v2", "Deploy everything now"]:
        res = parse_request(bad)
        assert res.needs_clarification is True
        assert res.clarification_question
        assert res.read_only is True


def test_parse_preserves_release_context():
    res = parse_request("Audit checkout_v2_3 in production", release_context=["needs QA sign-off"])
    assert res.release_context == ["needs QA sign-off"]

