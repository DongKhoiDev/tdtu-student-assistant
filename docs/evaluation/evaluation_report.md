# Evaluation Report

- Test rows: 225
- Evaluated rows: 900
- BERTScore rows: 900

## Metrics by config

| Config | N | BLEU-4 | ROUGE-L | BERTScore F1 | Keyword coverage | Retrieval hit rate | Avg latency ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 225 | 0.0770 | 0.3450 | 0.7061991577678256 | 0.4268 | N/A | 30995 |
| B | 225 | 0.0757 | 0.3036 | 0.6964316124386257 | 0.4081 | 0.1507537688442211 | 29247 |
| C | 225 | 0.8632 | 0.9215 | 0.963774347835117 | 0.9158 | N/A | 23616 |
| D | 225 | 0.3521 | 0.5674 | 0.8139696931838989 | 0.5882 | 0.1507537688442211 | 17856 |

## Files

- raw_results_4configs.jsonl
- metrics_by_config.csv
- metrics_by_category.csv
- retrieval_results.csv
- error_analysis.csv
- evaluation_summary.json
