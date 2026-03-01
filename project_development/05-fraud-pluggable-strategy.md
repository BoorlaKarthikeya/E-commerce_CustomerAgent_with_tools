# Step 05: Fraud detection – pluggable strategy

**Logged:** 2026-02-28

## Goal

Implement **fraud detection as a deterministic graph node** with a **hybrid pluggable strategy** (mock now, ML later); config-driven switching with no graph changes.

## What was done

- **Structure:** `app/fraud/` – `base.py`, `mock_strategy.py`, `ml_strategy.py`, `service.py`, `fraud_config.yaml`.
- **FraudStrategy** abstract class: `strategy_name` property; `score(params) -> FraudScoreResult` (fraud_probability, fraud_risk_level).
- **MockFraudStrategy:** Random probability 0–1; risk ≥0.8 → high, ≥0.5 → medium, else low.
- **MLFraudStrategy:** Placeholder; `score()` raises `NotImplementedError`.
- **fraud_config.yaml:** `active_strategy: "mock"` (or `"ml"`); `strategies: { mock: {}, ml: {} }`. Switching to ML = change YAML only.
- **FraudService:** Loads YAML, instantiates active strategy via factory; exposes `strategy_name` and `score(params)`.
- **Fraud node:** `app/graph/nodes/fraud.py` – calls `FraudService.score()` with state-derived params; logs `fraud_scoring` (trace_id, probability, risk_level, strategy_name); returns state update.
- **Graph:** Fraud node inserted between triage and decision; edges triage → fraud → decision → execution. EscalationState extended with `fraud_probability`, `fraud_risk_level`.
- **main.py:** Initial state and printed output include fraud fields.

## Run

```bash
uv run python app/main.py
```

To switch to ML later: implement `MLFraudStrategy.score()` and set `active_strategy: "ml"` in `fraud_config.yaml`.
