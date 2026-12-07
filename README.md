# Predicting threat actor escalation on Nulled.io

Code and results of the MSc thesis *Predicting threat actor escalation on Nulled.io* (2026).

## What this project does

The thesis asks to what extent machine learning can predict which users of an underground
hacker forum move from consuming crime content (replying in crime threads) to supplying
it (starting a crime thread) in a later period.

- **Data:** the leaked Nulled.io database (users, public posts, private messages;
  January 2015 to May 2016).
- **Thread labels:** the initial post of every thread is labelled crime, grey, benign or
  unclear (scheme of Hoheisel et al., 2026). The labels come from a large language model
  with a fixed prompt, validated against two rounds of human annotation.
- **Design:** strict out-of-time validation. Models are trained and tuned on the cut-off
  of 1 July 2015 (c1) and tested once on the cut-off of 1 January 2016 (c2). The
  evaluation plan for c2 was fixed on 17 November 2026, before c2 was used.
- **Models (RQ1):** two heuristic baselines, logistic regression, random forest, XGBoost
  and an MLP.
- **Feature groups (RQ2):** behavioural trajectories (`beh_`), NLP (`nlp_`) and social
  network (`sna_`) features, separately and combined.
- **Explanation (RQ3):** coefficients, SHAP, permutation importance and an error analysis
  by subgroup.

## The data is not included

The forum data contains personal information (user names, e-mail addresses, IP addresses,
private messages) and **cannot be shared**. The `data/` folder is therefore not part of
this repository, and neither are the human annotations or the cached LLM answers, because
they contain forum text.

To rerun the pipeline you need the three original files, placed in `data/raw/`:

```
data/raw/all_users_limited_meta.csv
data/raw/all_public_posts_limited_meta.csv
data/raw/all_private_messages_limited_meta.csv
```

All intermediate files are written to `data/interim/`. Every output in `results/` contains
only aggregated counts, scores and figures: no text, user names or contact details.

## Repository structure

```
src/            one script per pipeline step (01 to 13), plus helper modules
config/         LLM prompts, provisional forum tiers, annotation guide, data dictionary,
                feature labels and the corrections of the gold labels
results/        reports (Markdown) per step
results/figures thesis figures
tests/          unit tests of the helper functions
```

Important configuration files:

- `config/data_dictionary.md`: what a user, post, thread, reply and PM edge are in terms
  of the data; all code follows these definitions.
- `config/annotation_guide.md`: the guide used by the human annotators.
- `config/prompts/`: the LLM prompts (v2 is the final, frozen prompt; v1 and v3 are kept
  for the record). `config/prompts/README.md` lists the differences from Hoheisel et al.
- `src/config.py`: all dates, windows, seeds and file paths in one place.

## Installation

Python 3.12. From the project folder:

```
python -m venv .venv
.venv\Scripts\activate            (Windows)   or   source .venv/bin/activate   (macOS/Linux)
pip install -r requirements.txt
```

`requirements.txt` pins the main libraries; `requirements-lock.txt` records the full
environment that produced the results. Run the tests with `pytest`.

Only step 2 (LLM labelling) calls an external API. It needs an API key in a `.env` file
in the project folder: copy `.env.example` to `.env` and fill in the key. The `.env` file
is never committed. The answers are cached, so the labels
are fixed once produced and are never requested twice.

## Running the pipeline

Run every command from the project folder. Each step reads the output of the previous
step and can be rerun on its own. Most steps accept `--sample FRAC` for a quick test on a
fraction of the users (fixed seed).

**Step 1. Audit and cleaning**

```
python src/01_audit.py
```

**Step 2. Thread labels**

```
python src/02a_provisional_tiers.py                 # provisional tiers from the subforum (fallback)
python src/02b_gold_sample.py --round 1             # sample for the human annotators (also --round 2)
python src/02c_gold_agreement.py --round 1          # Cohen's kappa between the annotators
python src/02d_gold_set.py --round 1                # resolved gold set
python src/02e_label_text_check.py                  # counts of masked private details
python src/02b_llm_label.py --model MODEL --scope all --submit --confirm   # LLM labels (API calls)
python src/02b_llm_label.py --model MODEL --scope all --collect
python src/02f_llm_eval.py --round 2 --model MODEL --prompt v2            # LLM labels against the gold set
python src/02g_final_tiers.py                       # final thread tiers
```

`MODEL` is the key of a model in `config/llm_models.csv`. The model and prompt version used
in the thesis are recorded in `config/llm_models.csv`, `src/config.py` and the reports in `results/`.

**Step 3. Monthly and weekly user timelines**

```
python src/03_timelines.py --tiers final
```

**Step 4. Cohort and targets**

```
python src/04c_supply_labels.py --tiers final                  # main design (supply escalation)
python src/04c_supply_labels.py --tiers final_requests_grey    # sensitivity analysis
python src/04_labels.py --tiers final --design entry           # previous design, for the appendix
python src/04b_compare_tiers.py
```

**Step 5. Features (for both runs)**

```
python src/05_features.py --tiers final --run c1
python src/05b_features_nlp.py --tiers final --run c1
python src/05c_features_sna.py --tiers final --run c1
python src/05d_features_thread_context.py --tiers final --run c1
```

Repeat with `--run c2` for the test run.

**Pilot (preliminary).** The same steps 3 to 6 with `--tiers provisional` (thread tiers
from the subforum, `config/forum_tiers_provisional.csv`) give the pilot in `pilot.md`.
It only checked that the pipeline runs; its numbers are not final results.

**Step 6. Models on c1 only (cross-validation, RQ1)**

```
python src/06_models.py --tiers final --design supply   # baselines and untuned models
python src/06c_tuned_models.py --tiers final            # nested cross-validation, chooses the settings for c2
python src/06d_rq2_extra_sets.py                        # N only, S only, N + S (added later)
python src/06b_design_comparison.py
python src/13_tuning_range_check_c1.py
```

**Step 7. The single evaluation on c2 (RQ1, RQ2, RQ3)**

```
python src/07_test_c2.py
python src/07b_rq2_all_groups.py
python src/08_permutation_importance.py
```

**Steps 9 to 12. Robustness and descriptive checks**

```
python src/09_robustness.py
python src/10_feature_checks.py
python src/11_top100_c2.py
python src/12_activity_check.py
```

**Figures made from saved outputs**

```
python src/pipeline_figure.py
python src/plot_confusion_apa.py
```

## Which script produces which output

| Script | Report in `results/` | Figures in `results/figures/` |
|---|---|---|
| `01_audit.py` | `audit.md` | |
| `02b_gold_sample.py` | `gold_sample_round1.md`, `gold_sample_round2.md` | |
| `02c_gold_agreement.py` | `gold_agreement_round1.md`, `gold_agreement_round2.md` | |
| `02d_gold_set.py` | `gold_set_round1.md`, `gold_set_round2.md` | |
| `02e_label_text_check.py` | `label_text_masking.md` | |
| `02b_llm_label.py` | `llm_cost_estimate.md`, `llm_run_all_<model>.md` | |
| `02f_llm_eval.py` | `llm_eval_round1_<model>.md`, `llm_eval_round2_<model>.md` | |
| `02g_final_tiers.py` | `final_tiers.md` | |
| `04b_compare_tiers.py` | `tier_comparison.md` | |
| `03` to `06` with `--tiers final` | `main_supply.md` (main design), `main.md` (entry design); each step adds its own section | `main_supply_trajectories_*.png`, `main_trajectories_*.png` (from `05_features.py`) |
| `03` to `06` with `--tiers final_requests_grey` | `sensitivity_requests_grey_supply.md`, `sensitivity_requests_grey.md` | `sensitivity_requests_grey_supply_trajectories_*.png` |
| `03` to `06` with `--tiers provisional` | `pilot.md` (preliminary pilot) | `pilot_trajectories_c1.png` |
| `06b_design_comparison.py` | `design_comparison.md` | |
| `06c_tuned_models.py` | `search_spaces.md`, cross-validation sections of `main_supply.md` | |
| `07_test_c2.py` | `test_c2.md` | `test_c2_rq1_*.png`, `test_c2_rq2_groups.png`, `test_c2_rq3_coefficients.png`, `test_c2_rq3_shap.png`, `test_c2_rq3_error_rates.png` |
| `07b_rq2_all_groups.py` | `rq2_all_groups_c2.md` | `test_c2_rq2_all_groups.png` |
| `08_permutation_importance.py` | `permutation_importance_c2.md` | `test_c2_rq3_permutation.png` |
| `09_robustness.py` | `robustness.md` | |
| `10_feature_checks.py` | `feature_checks.md` | |
| `11_top100_c2.py` | `top100_summary.md` | |
| `12_activity_check.py` | `activity_check.md` (post hoc) | |
| `13_tuning_range_check_c1.py` | `tuning_range_check_c1.md` | |
| `feature_labels.py` | `feature_labels.md` | |
| `pipeline_figure.py` | | `pipeline.png` |
| `plot_confusion_apa.py` (reads `test_c2.md`) | | `confusion_matrix_apa.png`, `confusion_matrix_apa.pdf` |

`results/feature_list.md` (every feature with its definition, Appendix A) is written by
hand from `config/feature_labels.csv` and the code.

## Main result files

| File | Content |
|---|---|
| `results/audit.md` | data audit and cleaning decisions |
| `results/gold_agreement_round2.md`, `results/llm_eval_round2_*.md` | annotator agreement and LLM label quality (test round) |
| `results/main_supply.md` | cohort, targets and cross-validation results on c1 |
| `results/search_spaces.md` | hyperparameter search ranges |
| `results/test_c2.md` | the pre-declared evaluation on c2 (RQ1 to RQ3) |
| `results/rq2_all_groups_c2.md` | all feature groups, separately and combined |
| `results/permutation_importance_c2.md`, `results/robustness.md` | RQ3 and robustness |
| `results/feature_list.md` | every feature with its definition (Appendix A) |
| `results/design_comparison.md` | the previous design (entry) against the main design |

Results marked *post hoc* were added after the c2 results were first seen and are
reported as such in the thesis.

## Reproducibility

- Fixed random seed (42) everywhere; library versions are pinned.
- No feature uses information after the cut-off; this is checked in every modelling run.
- Snapshot fields from the May 2016 dump (reputation, member group, ban status) are used
  for validation only, never as features.
- TF-IDF, centroids, scalers and imputers are fitted on training data only; tuning splits
  are grouped by user.

## Reference

Hoheisel et al. (2026). *Assessing crime disclosure patterns in a large-scale cybercrime
forum.* arXiv:2603.01624.
