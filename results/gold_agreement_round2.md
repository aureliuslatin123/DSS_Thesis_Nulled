# Agreement between the two annotators, round 2: test set (Step 2)

Written by `src/02c_gold_agreement.py --round 2`. 100 initial thread posts, each labelled by annotator A and annotator B working alone. Labels as first given, before any discussion.

- **Cohen's kappa: 0.845** (95% bootstrap interval 0.741 to 0.926; 1,000 resamples of the items, seed 42).
- **Cohen's kappa, crime vs not crime: 0.814** (0.643 to 0.938): the labels benign, grey and unclear taken together as 'not crime'.
- Same label on 90 of 100 items (90.0%); 10 disagreements.
- Reading aid (Landis & Koch, 1977): 0.41-0.60 moderate, 0.61-0.80 substantial, above 0.80 almost perfect agreement.
- `unclear` counts as a label like the other three.

## Comparison between rounds

| round | items | same label % | kappa, 4 labels (95% CI) | same crime/not % | kappa, crime vs not (95% CI) |
| --- | --- | --- | --- | --- | --- |
| 1 (development set) | 100 | 50.0 | 0.301 (0.171 to 0.425) | 80.0 | 0.477 (0.279 to 0.653) |
| 2 (test set) | 100 | 90.0 | 0.845 (0.741 to 0.926) | 94.0 | 0.814 (0.643 to 0.938) |

Round 1 was labelled with annotation guide version 1, round 2 with version 2. The rounds hold different threads, drawn in the same way.

## Confusion matrix (rows: annotator A, columns: annotator B)

| A \ B | benign | grey | crime | unclear | total A |
| --- | --- | --- | --- | --- | --- |
| benign | 41 | 4 | 2 | 0 | 47 |
| grey | 0 | 31 | 4 | 0 | 35 |
| crime | 0 | 0 | 17 | 0 | 17 |
| unclear | 0 | 0 | 0 | 1 | 1 |
| total B | 41 | 35 | 23 | 1 | 100 |

## Label distribution per annotator

| label | A items | A % | B items | B % |
| --- | --- | --- | --- | --- |
| benign | 47 | 47.0 | 41 | 41.0 |
| grey | 35 | 35.0 | 35 | 35.0 |
| crime | 17 | 17.0 | 23 | 23.0 |
| unclear | 1 | 1.0 | 1 | 1.0 |

The sample holds the same number of threads from each provisional tier, so these shares are not the shares of the whole forum.

## Agreement per provisional tier

| provisional tier | items | same label | agreement % |
| --- | --- | --- | --- |
| benign | 25 | 22 | 88.0 |
| grey | 25 | 22 | 88.0 |
| crime | 25 | 22 | 88.0 |
| unknown | 25 | 24 | 96.0 |

## Checks on the two files

- Both files hold the 100 items of the sample; item ids, subforums, titles and texts are equal to the original sample (rebuilt from the cleaned posts); all labels are one of benign, grey, crime, unclear.
- Entries that were not a label and were corrected by the annotator afterwards (`config/gold_label_corrections.csv`; the annotator files are not changed): 1.

| round | annotator | item_id | entered_label | corrected_label | date | reason |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | B | 75 | bgrey | grey | 2026-11-17 | Typo in the label cell; annotator B gave the label afterwards |

## Disagreements

The 10 items with two different labels are in `data/interim/gold/gold_disagreements_round2.csv` (not committed: it contains post text), with both labels, both comments and an empty column `final_label` for the agreed label.
