# ADR-001: Modular monolith with hexagonal layers

Status: Accepted

## Context
The trade agent repo mixed three products, two paper-trading paths and 200+ flat env vars. We need clear boundaries with minimal operational burden for a single user.

## Decision
One backend codebase deployed as two processes (api, worker) sharing PostgreSQL. Inside: modules (foundation, etf-universe, sip-engine, ml-lab, backtest, later pledge-margin, strategy-lab) with `domain / application / adapters` layers. Brokers, data, models behind ports.

## Consequences
- Simple deploy (docker-compose); easy replay and testing with fake adapters.
- Microservices rejected: operational cost without benefit at this scale.
- Module boundaries enforced by import rules (checked in CI later).
- A single paper/live execution path (`BrokerPort`) prevents the old dual-path problem.
