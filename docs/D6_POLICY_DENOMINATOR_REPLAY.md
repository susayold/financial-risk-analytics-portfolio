# D6 policy replay: where the percentages come from

Run from repository root with Python 3.11 or later. It reads only the released aggregate CSV/JSON files and prints derived counts. It does not regenerate the website or replay private account-level predictions.

```sh
python scripts/audit_d6_policy_replay.py
python -m unittest discover -s tests -p test_d6_policy_replay_audit.py
```

The script checks that the three [2017 replay rows](../block-d/D6_DECISION_POLICY/D6_OOT_POLICY_REPLAY.csv) retain both [cutoffs selected on Validation-2016](../block-d/D6_DECISION_POLICY/D6_POLICY_SCENARIOS.csv). It reconstructs each route's whole number of observed events from the released count and rate, then ties the totals to [Page 03](../public/data/page-03-model-decisioning.json) and rates, routing and exposures to [Page 04](../public/data/page-04-loss-policy-stress.json).

| Historical simulation | Auto-approved accounts | Observed bad routed to review | Observed bad routed to decline | Bad capture |
|---|---:|---:|---:|---:|
| Growth | 35,362 | 1,418 | 2,520 | 3,938 / 5,892 = 66.84% |
| Balanced | 21,677 | 266 | 5,082 | 5,348 / 5,892 = 90.77% |
| Conservative | 4,889 | 71 | 5,777 | 5,848 / 5,892 = 99.25% |

The denominator is **5,892 observed bad accounts among 44,221 historical OOT accounts**. Manual review and decline are separate actions, but both are outside automatic approval. Growth to Balanced routes 1,410 additional observed bad accounts outside auto approval and 12,275 additional observed good accounts outside auto approval: 13,685 fewer automatic approvals on this historical dataset. This is not evidence that losses would have been prevented, including for accounts that were only routed to review.

The routes sum to the same **$614.18M EAD proxy** and **$73.65M expected-loss proxy** under every policy because the analysis partitions the same historical cohort. An approved-route loss figure is not the portfolio-wide loss reduction. No thresholds, predictive scores, published figures, regulatory claims, or released files change.
