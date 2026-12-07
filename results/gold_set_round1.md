# Gold set, round 1: development set (Step 2)

Written by `src/02d_gold_set.py --round 1`. 100 initial thread posts with one gold label each: 50 on which annotators A and B agreed at once, and 50 on which they differed and then settled on a final label. File: `data/interim/gold/gold_set_round1.csv` (not committed: it contains post text).

Agreement between the annotators on the labels as first given is in `results/gold_agreement_round1.md`.

## Gold labels

| gold label | agreed | resolved | total |
| --- | --- | --- | --- |
| benign | 19 | 15 | 34 |
| grey | 16 | 23 | 39 |
| crime | 15 | 11 | 26 |
| unclear | 0 | 1 | 1 |
| total | 50 | 50 | 100 |

## How the disagreements were resolved

- Final label = A's first label: 21 of 50; = B's first label: 26; a label neither of them gave first: 3.
- First label equal to the gold label (after the revision below), over all 100 items: A 65, B 83.
- Resolved items with a resolution note: 50 of 50.

## Gold labels revised after the guide changed

7 gold labels were changed under the revised annotation guide (`config/gold_relabels.csv`); 1 kept the label with a revised reason. All tables in this report use the labels after this revision. The label before it is in the column `first_gold_label` of the gold file.

| item_id | old_label | new_label | note |
| --- | --- | --- | --- |
| 22 | unclear | grey | relabelled under guide v2 rule 7: a few logins or accounts for one service given away |
| 27 | unclear | grey | relabelled under guide v2 rule 7: one login for a game account given away (rule 8 gives the same label) |
| 42 | unclear | grey | relabelled under guide v2 rule 8: a game account offered for sale |
| 43 | unclear | grey | relabelled under guide v2 rule 8: a game account wanted |
| 61 | benign | grey | relabelled under guide v2 rule 8: a game account offered in exchange |
| 63 | benign | grey | relabelled under guide v2 rule 8: a game account offered for trade |
| 73 | unclear | crime | relabelled under guide v2 rule 6: a program that tests logins is a hacking tool |
| 62 | crime | crime | label kept; reason revised under guide v2 rule 10: paid content is sold on (adult content by itself is not crime) |

Gold labels before the revision: benign 36, grey 33, crime 25, unclear 6.

## Gold label per provisional tier

Rows: the provisional tier of the item's subforum (the strata of the sample, 25 items each). Columns: the gold label of the item's initial post.

| provisional tier \ gold label | benign | grey | crime | unclear |
| --- | --- | --- | --- | --- |
| benign | 17 | 6 | 2 | 0 |
| grey | 5 | 13 | 7 | 0 |
| crime | 2 | 7 | 16 | 0 |
| unknown | 10 | 13 | 1 | 1 |

The provisional tier equals the gold label for 46 of the 75 items from benign, grey and crime subforums (61%). The 'unknown' tier (Archive and similar subforums) has no label to compare with.

## Checks before writing

- Both annotator files: the items of the sample, texts unchanged, all labels valid (the same checks as in `02c_gold_agreement.py`).
- Disagreements file: exactly the 50 items on which A and B differ, texts and both labels unchanged, every final label one of benign, grey, crime, unclear.
