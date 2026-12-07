# Robustness (Step 9)

Written by `src/09_robustness.py`. Primary model with its c1 setting, as in `07_test_c2.py`.

## Without users banned at the dump date

Banned = `snap_g_title = 'Banned'` on 6 May 2016 (the ban date is unknown). Banned users are left out of both the c1 training data and the c2 test data; ban status is never a feature.

| users | c1 users | c2 users | c2 positives | c2 prevalence | AUPRC c2 (95% CI) | AUPRC / prevalence | ROC-AUC c2 (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all users (main result) | 17,483 | 21,207 | 802 | 0.038 | 0.082 (0.071 to 0.096) | 2.17 | 0.664 (0.645 to 0.684) |
| without users banned at the dump date | 13,870 | 20,018 | 698 | 0.035 | 0.078 (0.067 to 0.094) | 2.25 | 0.661 (0.640 to 0.683) |

Share of banned users per group:

| run | group | users | banned at the dump date % |
| --- | --- | --- | --- |
| c1 | starters (y = 1) | 1,169 | 30.4 |
| c1 | non-starters (y = 0) | 16,314 | 20.0 |
| c2 | starters (y = 1) | 802 | 13.0 |
| c2 | non-starters (y = 0) | 20,405 | 5.3 |

## Manual check (reduced to 40 users)

10 users from each cell of the c2 confusion matrix of the primary model (threshold 0.576 from c1): true positives, false negatives, false positives, true negatives; random with seed 42, in mixed order. Non-starters (false positives, true negatives) are drawn only from users who started at least one thread in the label window: only then can 'did not start a crime thread' be wrong (pool sizes: true positive 367, false negative 435, false positive 611, true negative 648). File: `data/interim/final/manual_check_c2.csv` (not committed: thread titles). No user names; the key to user ids is a separate file.

For each user: activity in the feature window (posts, crime-thread posts, threads started, subforums, top 3 subforums), activity in the label window, and up to 3 threads the user started in the label window (title cut at 120 characters, masked as for the LLM; subforum; LLM label). Fill in the two CHECK columns: does 'started a crime thread' look right from these threads? The 'cell' column shows the model's result; judge the label, not the model.
