import pytest
from handler import execute_action, handle_webhook

@pytest.fixture
def base_payload():
    return {
        "subscription_id": "sub_1Nxyz7890",
        "billing_cycle_anchor": 1715856000,
        "internal_usage_count": 4520,
        "stripe_metered_usage_count": 4485,
        "unit_price_cents": 15,
        "currency": "usd",
        "reconciliation_threshold_percent": 0.05
    }

def test_execute_action_primary_invariants(base_payload):
    """Test primary action with standard payload and verify numeric invariants."""
    result = execute_action("audit_usage_event_discrepancy", base_payload, {})
    
    assert result["action"] == "audit_usage_event_discrepancy"
    assert result["subscription_id"] == "sub_1Nxyz7890"
    assert result["status"] == "OK"
    assert result["actionable"] is True
    
    analysis = result["analysis"]
    assert analysis["discrepancy"] == 35
    assert analysis["revenue_impact"] == 5.25
    assert pytest.approx(analysis["variance"], 0.001) == 0.00774

def test_execute_action_secondary_actions_and_edge_cases():
    """Test multiple actions and high-variance edge cases."""
    actions = ["reconcile_metered_billing_cycles", "generate_revenue_leakage_report"]
    payload = {
        "subscription_id": "sub_999",
        "internal_usage_count": 1000,
        "stripe_metered_usage_count": 500,
        "unit_price_cents": 100,
        "reconciliation_threshold_percent": 0.10
    }
    
    for action in actions:
        result = execute_action(action, payload, {"access_token": "secret"})
        assert result["action"] == action
        assert result["status"] == "CRITICAL"
        assert result["sync_status"] == "authenticated_ready"
        assert result["analysis"]["revenue_impact"] == 500.0

def test_handle_webhook_integration(base_payload):
    """Verify webhook classification and successful handling."""
    event_type = "invoice.updated"
    response = handle_webhook(event_type, base_payload, {})
    
    assert response["handled"] is True
    assert response["event_type"] == event_type
    assert "result" in response
    assert response["result"]["action"] == "reconcile_metered_billing_cycles"

def test_boundary_and_invalid_values():
    """Test resilience against zero values and missing keys."""
    # Test zero usage
    zero_payload = {
        "subscription_id": "sub_0",
        "internal_usage_count": 0,
        "stripe_metered_usage_count": 0,
        "unit_price_cents": 10
    }
    res = execute_action("audit_usage_event_discrepancy", zero_payload, {})
    assert res["analysis"]["discrepancy"] == 0
    assert res["analysis"]["variance"] == 0.0
    
    # Test missing keys
    with pytest.raises(ValueError, match="Missing required payload keys"):
        execute_action("audit_usage_event_discrepancy", {"subscription_id": "fail"}, {})

    # Test unsupported webhook
    unsupported = handle_webhook("charge.refunded", {}, {})
    assert unsupported["handled"] is False
    assert unsupported["reason"] == "unsupported_event"

def test_negative_discrepancy():
    """Verify behavior when internal usage is less than stripe usage."""
    payload = {
        "subscription_id": "sub_neg",
        "internal_usage_count": 100,
        "stripe_metered_usage_count": 150,
        "unit_price_cents": 10
    }
    result = execute_action("audit_usage_event_discrepancy", payload, {})
    assert result["analysis"]["discrepancy"] == -50
    assert result["actionable"] is False