# Gold set, round 2: test set (Step 2)

Written by `src/02d_gold_set.py --round 2`. 100 initial thread posts with one gold label each: 90 on which annotators A and B agreed at once, and 10 on which they differed and then settled on a final label. File: `data/interim/gold/gold_set_round2.csv` (not committed: it contains post text).

Agreement between the annotators on the labels as first given is in `results/gold_agreement_round2.md`.

## Gold labels

| gold label | agreed | resolved | total |
| --- | --- | --- | --- |
| benign | 41 | 3 | 44 |
| grey | 31 | 5 | 36 |
| crime | 17 | 2 | 19 |
| unclear | 1 | 0 | 1 |
| total | 90 | 10 | 100 |

## How the disagreements were resolved

- Final label = A's first label: 6 of 10; = B's first label: 4; a label neither of them gave first: 0.
- First label equal to the gold label (after the revision below), over all 100 items: A 96, B 94.
- Resolved items with a resolution note: 10 of 10.

## Gold labels revised after the guide changed

0 gold labels were changed under the revised annotation guide (`config/gold_relabels.csv`); 0 kept the label with a revised reason. All tables in this report use the labels after this revision. The label before it is in the column `first_gold_label` of the gold file.



Gold labels before the revision: benign 44, grey 36, crime 19, unclear 1.

## Gold label per provisional tier

Rows: the provisional tier of the item's subforum (the strata of the sample, 25 items each). Columns: the gold label of the item's initial post.

| provisional tier \ gold label | benign | grey | crime | unclear |
| --- | --- | --- | --- | --- |
| benign | 21 | 2 | 2 | 0 |
| grey | 5 | 16 | 3 | 1 |
| crime | 4 | 8 | 13 | 0 |
| unknown | 14 | 10 | 1 | 0 |

The provisional tier equals the gold label for 50 of the 75 items from benign, grey and crime subforums (67%). The 'unknown' tier (Archive and similar subforums) has no label to compare with.

## Checks before writing

- Both annotator files: the items of the sample, texts unchanged, all labels valid (the same checks as in `02c_gold_agreement.py`).
- Disagreements file: exactly the 10 items on which A and B differ, texts and both labels unchanged, every final label one of benign, grey, crime, unclear.
