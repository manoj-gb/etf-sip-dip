# Implementation Plan: Pledge and Collateral Margin

**Branch**: `007-pledge-margin` | **Spec**: [spec.md](spec.md) | **Status**: design only

## Summary
Collateral domain model and `CollateralPort` with Dhan and Paper adapters; margin dashboard; limits feeding the Strategy Lab risk engine.

## Technical Context
Same stack as 001. **Dependencies**: broker SDK (dhanhq) at implementation. **Testing**: domain unit tests, adapter contract tests with recorded responses. **Constraints**: depository authorisation may require manual step.

## Constitution Check
I paper adapter default; II audit of all pledge actions; III limits configurable; VI fees modelled. PASS.

## Project Structure
```text
backend/app/domain/collateral/ capacity.py, utilisation.py, stress.py
backend/app/application/collateral/ pledge.py, snapshot.py
backend/app/adapters/broker/ dhan_collateral.py, paper_collateral.py
backend/app/api/routers/collateral.py
frontend/src/pages/strategy-lab/ (Margin tab)
```

## Decisions
- Capacity = sum(qty x ltp x (1 - haircut)); usable = capacity x `collateral_use_fraction`.
- Utilisation = margin used / usable; thresholds warn/hard configurable.
- Pledge actions are two-step: request -> confirmation (manual depository auth if required) -> status poll.
