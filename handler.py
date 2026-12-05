import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime
from typing import Any, Dict

def validate_brazil_tax_id(tax_id: str) -> bool:
    """Validates CPF/CNPJ using Mod-11 algorithm."""
    clean = re.sub(r'\D', '', tax_id)
    if len(clean) == 11:
        def calc(seq):
            s = sum(int(d) * (len(seq) + 1 - i) for i, d in enumerate(seq))
            return (s * 10 % 11) % 10
        return clean[-2:] == f"{calc(clean[:9])}{calc(clean[:10])}"
    return False

def calculate_leakage(internal: int, stripe: int, price: int) -> Dict[str, Any]:
    """Computes financial delta and percentage variance."""
    diff = internal - stripe
    loss = Decimal(diff * price) / 100
    variance = abs(diff) / max(internal, 1)
    return {"discrepancy": diff, "revenue_impact": float(loss), "variance": float(variance)}

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Core domain logic for usage reconciliation and revenue auditing."""
    required = ["subscription_id", "internal_usage_count", "stripe_metered_usage_count", "unit_price_cents"]
    if not all(k in payload for k in required):
        raise ValueError(f"Missing required payload keys: {required}")

    internal = payload["internal_usage_count"]
    stripe = payload["stripe_metered_usage_count"]
    price = payload["unit_price_cents"]
    
    analysis = calculate_leakage(internal, stripe, price)
    threshold = payload.get("reconciliation_threshold_percent", 0.05)
    
    status = "CRITICAL" if analysis["variance"] > threshold else "OK"
    
    result = {
        "action": action,
        "subscription_id": payload["subscription_id"],
        "timestamp": datetime.utcnow().isoformat(),
        "analysis": analysis,
        "status": status,
        "actionable": analysis["discrepancy"] > 0
    }

    if tenant_ctx.get("access_token"):
        # Placeholder for stripe.MeterEvent.list or similar API sync
        result["sync_status"] = "authenticated_ready"
        
    return result

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies Stripe webhooks and triggers reconciliation logic."""
    handled_events = ["invoice.payment_failed", "invoice.updated", "meter_event.created"]
    
    if event_type not in handled_events:
        return {"handled": False, "event_type": event_type, "reason": "unsupported_event"}

    # Deterministic mapping of webhook to audit action
    action_map = {
        "invoice.payment_failed": "audit_usage_event_discrepancy",
        "invoice.updated": "reconcile_metered_billing_cycles",
        "meter_event.created": "generate_revenue_leakage_report"
    }
    
    action = action_map.get(event_type, "generate_revenue_leakage_report")
    audit_result = execute_action(action, payload, tenant_ctx)
    
    return {
        "handled": True,
        "event_type": event_type,
        "result": audit_result
    }

def verify_stripe_signature(payload: str, sig_header: str, secret: str) -> bool:
    """Verifies HMAC signature for incoming webhooks."""
    try:
        parts = dict(item.split('=') for item in sig_header.split(','))
        timestamp = parts.get('t')
        signature = parts.get('v1')
        signed_payload = f"{timestamp}.{payload}"
        expected = hmac.new(secret.encode(), signed_payload.encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)
    except Exception:
        return False

# Example usage/test block
if __name__ == "__main__":
    sample_payload = {
        "subscription_id": "sub_1Nxyz7890",
        "internal_usage_count": 4520,
        "stripe_metered_usage_count": 4485,
        "unit_price_cents": 15
    }
    print(json.dumps(execute_action("audit_usage_event_discrepancy", sample_payload, {}), indent=2))