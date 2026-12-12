# Requirements Quality Checklist: ML Model Lab

- [x] Label, features, protocol and leakage controls defined
- [x] All requested metrics listed (accuracy, precision, recall, F1) plus AUC, Brier, calibration, decision value
- [x] Promotion/demotion rules measurable
- [x] Jev failure and budget behaviour specified
- [x] Realistic-expectation assumption stated
- [x] Default horizon is 5 trading days (`ml.horizon_days`). Labels stay binary unless `ml.label_multiclass` is true
- [x] Jev stays off until `TYPESAFE_API_KEY` is set. An empty key abstains and does not call the API. No key is stored in the repo
- [x] India VIX and FII/DII are optional saved files (`data.india_vix_file`, `data.fii_dii_file`). Empty paths leave the features unset. The lab does not scrape NSE
