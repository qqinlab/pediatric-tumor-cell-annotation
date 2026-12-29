# Eight cell-type classifiers on held-out ScPCA samples

**29 December 2026 · v8 computational reference · exploratory benchmark (HOLD)**

All eight classifiers made predictions for the same 18,850 cells from 13 held-out patient groups. Fine-tuned scGPT had the highest observed cell-level macro-F1 (0.8636) and accuracy (98.33%). Fine-tuned scFoundation accepted the most predictions (18,427 of 18,850, or 97.76%). These results measure agreement with the project's frozen computational labels. Clinical performance and transfer to other datasets remain untested here.

[Results table](heldout_summary.tsv) · [Paired changes](finetuning_gain.tsv) · [Class metrics](per_class.tsv) · [Confusion counts](confusion.tsv)

![Eight classifiers ordered by cell-level macro-F1, with 95% bootstrap intervals](heldout_overview.svg)

| Rank | Classifier | Macro-F1 | 95% CI | Accuracy | Coverage | Accuracy on accepted cells |
| ---: | :--- | ---: | :--- | ---: | ---: | ---: |
| 1 | scGPT FT | **0.8636** | 0.7584–0.8936 | **98.33%** | 96.36% | 99.45% |
| 2 | UCE | 0.8446 | 0.7572–0.8963 | 97.69% | 94.83% | 99.50% |
| 3 | TranscriptFormer | 0.8409 | 0.7538–0.8965 | 97.72% | 86.51% | **99.80%** |
| 4 | scGPT | 0.8322 | 0.7192–0.8826 | 97.35% | 94.24% | 99.44% |
| 5 | scFoundation | 0.8113 | 0.7076–0.8459 | 97.03% | 95.52% | 98.36% |
| 6 | scFoundation FT | 0.8026 | 0.6947–0.8449 | 97.23% | **97.76%** | 97.97% |
| 7 | Geneformer | 0.7975 | 0.7247–0.8219 | 95.55% | 85.31% | 99.07% |
| 8 | SCimilarity | 0.6998 | 0.5895–0.7841 | 86.54% | 71.53% | 98.37% |

FT denotes fine-tuning. Others use frozen encoders with trained classification heads. Rank orders point estimates only. The labels `scgpt_ft` and `scfoundation_ft` in these tables identify this experiment's fine-tuned models.

## What changed after fine-tuning?

Values are changes in percentage points relative to each model's frozen baseline. Intervals use paired resampling.

| Encoder | Macro-F1 change (95% CI) | Accuracy change (95% CI) | Coverage change (95% CI) |
| :--- | ---: | ---: | ---: |
| scGPT | +3.14 (−0.32 to +5.72) | +0.98 (+0.30 to +1.60) | +2.12 (+1.18 to +3.19) |
| scFoundation | −0.88 (−2.46 to +1.44) | +0.19 (−0.53 to +0.95) | +2.24 (+1.06 to +3.26) |

Both macro-F1 intervals include zero. Coverage increased for both encoders. For scFoundation, validation ensemble macro-F1 rose from 0.8508 to 0.8586 while the held-out estimate fell from 0.8113 to 0.8026. The differences illustrate why the validation and test tables are reported separately.

## Design and interpretation

- **Cohort.** ScPCA pediatric clinical samples only. The 145,642 cells were split by patient group into 107,822 training cells (62 groups), 18,970 validation cells (13 groups) and 18,850 test cells (13 groups). No group crossed splits. All eight classifiers had usable predictions on the complete common test set. Adult tumor and normal reference cohorts were excluded.
- **Reference.** This experiment used 17 training classes from the existing v8 computational coarse reference. Twelve have support in the held-out set. The smallest test classes included neutrophils (8), dendritic cells (9) and monocytes (14). Interpret their estimates cautiously. The repository's earlier [four-source benchmark](../heldout_by_source.tsv) uses different cells, labels and scoring. The weights under [models](../../models) belong to that earlier release.
- **Features and training.** All models started from a shared raw-count panel of 9,765 genes, with model-specific mapping. Each model used seeds 2026, 2027 and 2028. The FT arms updated the last two encoder blocks and classification head. scGPT used a 1,200-token limit. scFoundation kept all detected genes after mapping 9,617 columns to its 19,264-gene axis. Each seed's checkpoint maximized validation cell-level macro-F1.
- **Prediction.** Mean seed logits were temperature-scaled. Five-fold grouped cross-fitting on validation patients supplied confidence scores for class-specific thresholds. Threshold selection targeted empirical precision of 0.95 with at least 20 accepted validation predictions per class. This target carries no guarantee on held-out samples. Prediction files were fixed before test scoring.
- **Metrics.** Accuracy and macro-F1 use all top-1 calls before rejection. Macro-F1 averages F1 over classes present in the reference for each pooled sample, assigning zero for undefined F1. Coverage is the fraction of accepted cells. Accepted accuracy uses those cells only. A prediction outside the observed reference classes still counts as an error. No patient-level F1 was calculated.
- **Intervals.** For each of 5,000 draws, 13 patient groups were sampled with replacement and all their cells were pooled with multiplicity. All models used the same draws (NumPy PCG64, seed 20261209). We report 2.5th and 97.5th percentiles with linear interpolation. The paired intervals use the difference within each draw. These intervals capture test-group sampling variation with fixed models.

## Files and verification

| File | Contents |
| --- | --- |
| [heldout_summary.tsv](heldout_summary.tsv) | Eight rows with point estimates, intervals, denominators and valid draw counts |
| [finetuning_gain.tsv](finetuning_gain.tsv) | Two paired contrasts for four metrics. `delta` is a fraction and `*_pp` denotes percentage points |
| [coverage.tsv](coverage.tsv) | Accepted, rejected and correctly accepted cell counts |
| [class_support.tsv](class_support.tsv) | Reference counts in each split |
| [per_class.tsv](per_class.tsv) and [confusion.tsv](confusion.tsv) | Test precision, recall and F1 for observed classes, and nonzero confusion counts |
| [validation_seeds.tsv](validation_seeds.tsv) and [validation_summary.tsv](validation_summary.tsv) | Best epochs, individual validation scores, their mean and the score from mean logits |

The public files contain aggregates only. Individual cells, patient groups, model parameters and internal records stay in the restricted research environment. The following commands run in this directory with Python 3.9+ and the standard library. The consistency check uses published counts. Recomputing the bootstrap requires the restricted group assignments.

```bash
sha256sum -c SHA256SUMS
python3 verify_tables.py
python3 plot_results.py heldout_summary.tsv heldout_overview.svg
```
