# Thread labelling prompt, version 1

Status: **version 1, kept for the record. The final prompt is v2 (frozen 2026-11-17).**
A change to the prompt gets a new version number (v2, ...); files
of an older version are never edited, so every label can be traced to its exact prompt.

Files:

- `thread_label_v1_system.txt`: system prompt.
- `thread_label_v1_user.txt`: user prompt with the places `{subforum}`, `{title}` and `{text}`.

## Where it comes from

Adapted from Hoheisel et al. (2026), arXiv:2603.01624, Appendix A (Figure 6 = system
prompt, Figure 7 = user prompt).

**Check before use.** The full text of Figures 6 and 7 could not be copied
automatically; only their structure and short quotes were retrieved. The student must
put this draft next to Appendix A and confirm or correct the wording.

| Part | In this draft | Source |
| --- | --- | --- |
| Role sentence ("You are a content classification assistant ...") | verbatim | Fig. 6 |
| Rule 1, ignore third-party content | reworded | Fig. 6 |
| Rule 2, less severe category when in doubt, "but only if there is no direct indication of criminal intent or context" | the quoted part is verbatim, the rest reworded | Fig. 6 |
| Rule 3, do not speculate | reworded | Fig. 6 |
| Four steps (summarise, criminal behaviour?, which category, conclude with one label) | same structure, reworded | Fig. 7 |
| "Respond with ONLY the final label." | verbatim | Fig. 7 |
| Input fields "Sub-forum", "Post Title", "Post Content" | same names | Fig. 7 |

## Differences from Hoheisel et al. (to report in Methods)

1. **No comment summary.** Their prompt also receives an LLM summary of all replies in
   the thread ("Comment Summary"). Here only the initial post, its title and the
   subforum name are given (decision of 2026-11-16). The sentence that introduces the
   inputs and step 1 no longer mention comments.
2. **Label definitions.** The four definitions are the ones fixed in the study design and used
   word for word in the thesis and in the annotation guide. Their Figure 7 has longer
   lists of examples per label; those are not copied.
3. **Label name.** They write "crime related"; here the label is `crime`. The answer
   "crime related" is accepted and stored as `crime`.
4. **Explanation of placeholders.** One sentence explains `_URL_`, `_EMAIL_`,
   `_CREDENTIAL_`, `_HANDLE_`, `_IP_` and `[...]`.
5. **Model and settings.** They used OpenAI GPT-4.1 through the batch API and do not
   report a temperature. Here: Claude models, which do not accept a temperature; answers
   are cached, so labels are fixed once produced.
6. **Forum-specific decision rules (v2).** Version 2 adds the decision rules 6 to 14 of
   the annotation guide v2 in short form (tools and checkers, logins, game accounts,
   cheats, paid content, the sub-forum as context, the strict rule for `unclear`). They
   come from the calibration round (round 1).
7. **Structure (v2).** In v2 all fixed text (role, rules, steps, definitions, decision
   rules, placeholders) is in the system prompt and the user message holds only the
   sub-forum, title, post and "Respond with ONLY the final label." In v1, as in
   Hoheisel et al., the steps and definitions were in the user message. The move makes
   the fixed text cacheable (the same for every thread); the words are unchanged.

## Input preparation (same for annotators and LLM)

Code: `prepare_label_text` in `src/label_text.py`; values in `src/config.py`.

- Text = cleaned initial post (HTML and quoted text removed in Step 1).
- URLs become `_URL_`, e-mail addresses become `_EMAIL_` (as in Hoheisel et al.).
- Logins become `_CREDENTIAL_` (a list of N: `_CREDENTIAL_ x N`), chat contacts
  become `_HANDLE_` and IP addresses become `_IP_` (a list of N: `_IP_ x N`). This is an addition to Hoheisel et al. Counts and limits are in
  `results/label_text_masking.md`. Round 1 of the annotation was done before this
  masking; the LLM always gets the masked text.
- Texts longer than 2,000 characters are cut and end with `[...]`.
- No user name or author id is sent.

## Settings for the run (to be logged for DSECT)

- Temperature 0.
- Maximum output: a few tokens (the answer is one label).
- Log per call: model name and exact version, prompt version, date.
- Cache every response on disk, keyed by prompt version, model and thread id, so labels
  are reproducible and nothing is billed twice.
- Reading the answer: lower-case, strip spaces, quotes and full stops. `crime related`
  and `crime` become `crime`; `grey`/`gray` become `grey`. Any other answer is stored as
  given and flagged as invalid; it is not silently turned into `unclear`.

## Still open (decisions for the student)

1. Which model and provider. This also decides the cost; with about 121,000 initial
   posts the run is small.
2. Whether to repeat a sample several times to measure consistency, as Hoheisel et al.
   did (100 threads, 10 runs, 95% average agreement).
3. Their validation: 100 posts labelled by four researchers; LLM accuracy 83.0, F1 83.7.
   They report no agreement statistic between the humans. This thesis reports Cohen's
   kappa between two annotators, then LLM accuracy and macro-F1 against the gold set.

## Prompt versions and the final choice

| Version | What changed | Round 1: accuracy | macro-F1 | crime F1 |
| --- | --- | --- | --- | --- |
| v1 | Hoheisel et al. structure and definitions | 0.610 | 0.525 | 0.658 |
| v2 | + decision rules 6-14 of guide v2; fixed text in the system prompt | 0.740 | 0.626 | 0.847 |
| v3 | v2 + stricter `unclear` rule and stronger cheats rule, with examples | 0.720 | 0.632 | 0.769 |

**Final: v2, frozen on 2026-11-17.** Chosen by crime-vs-not-crime F1, with four-label
macro-F1 as tie-breaker (agreed beforehand). Model claude-haiku-5-5; round 1 is the
development set, so these numbers are optimistic. The reported numbers come from round 2.
