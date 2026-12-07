# Gold sample for thread labels, round 2: test set (Step 2)

Written by `src/02b_gold_sample.py --round 2` (seed 43). 100 initial thread posts, 25 from each provisional tier, drawn at random from the 121,151 threads started in the observed period that were not in an earlier round (121,251 threads in total, 100 left out). The files are in `data/interim/gold/` and are not committed, because they contain post text.

| stratum | items | subforums | threads to draw from |
| --- | --- | --- | --- |
| benign | 25 | 9 | 27,024 |
| grey | 25 | 11 | 49,243 |
| crime | 25 | 9 | 11,087 |
| unknown | 25 | 5 | 33,797 |

- Text length (characters, after preparation): median 141, longest 2,006; 6 texts were cut at 2,000 characters; 0 have no text (title only).
- URLs and e-mail addresses are replaced by `_URL_` and `_EMAIL_` (as in Hoheisel et al. 2026); logins by `_CREDENTIAL_` and chat contacts by `_HANDLE_`.
- Items with a masked login or chat contact: 11.
- No author id or user name is exported.
- Labels to fill in: benign, grey, crime, unclear. Instructions: `config/annotation_guide.md`.
