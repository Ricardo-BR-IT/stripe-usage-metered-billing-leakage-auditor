# Stripe Usage-Metered Billing Leakage Auditor (STRIPE)

Automatically reconciles Stripe Metered Billing usage events against internal product database logs to identify and recover revenue leakage caused by dropped API events or mismatched billing cycles.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/stripe/stripe-usage-metered-billing-leakage-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/stripe/stripe-usage-metered-billing-leakage-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/stripe/stripe-usage-metered-billing-leakage-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/stripe-usage-metered-billing-leakage-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
