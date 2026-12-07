# Gold sample for thread labels (Step 2)

Written by `src/02b_gold_sample.py` (seed 42). 100 initial thread posts, 25 from each provisional tier, drawn at random from all 121,251 threads started in the observed period. The files are in `data/interim/gold/` and are not committed, because they contain post text.

| stratum | items | subforums | threads to draw from |
| --- | --- | --- | --- |
| benign | 25 | 10 | 27,049 |
| grey | 25 | 12 | 49,268 |
| crime | 25 | 10 | 11,112 |
| unknown | 25 | 4 | 33,822 |

- Text length (characters, after preparation): median 158, longest 2,006; 6 texts were cut at 2,000 characters; 0 have no text (title only).
- URLs and e-mail addresses are replaced by `_URL_` and `_EMAIL_` (as in Hoheisel et al. 2026).
- No author id or user name is exported.
- Labels to fill in: benign, grey, crime, unclear. Instructions: `config/annotation_guide.md`.
