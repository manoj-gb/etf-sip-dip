# Quickstart: Strategy Lab (future)

Not runnable until implemented, after 003 and 007 are live in paper. Target flow:
1. `GET /api/v1/strategy-lab/status` shows unlock progress (holdings vs threshold).
2. Clone "ORB" template; set range 15 min, 1:3 R; save version 1.
3. Backtest 3 years; read scorecard: win rate, expectancy with CI, drawdown, risk of ruin.
4. `GET /strategies/versions/{vid}/gate` lists unmet conditions (OOS, paper days).
5. Deploy to paper; watch execution log; verify daily -1% stop and +3% lock by simulation.
6. After the gate passes and live checklist is green, deploy live at 1 lot.
