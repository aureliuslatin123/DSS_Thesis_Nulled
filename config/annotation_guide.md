# Annotation guide: thread labels (version 2)

Version 2, final, 2026-11-16. Used for round 2. Rules 6 to 14 are new; they come from the
50 disagreements of round 1 and were agreed by annotators A and B. Version 1 (used in
round 1) is in the git history of this file.

You label 100 opening posts of forum threads. Each of the two annotators works alone in
their own file and does not discuss items with the other until both are finished.

- Annotator A: `data/interim/gold/gold_sample_round2_annotator_A.csv`
- Annotator B: `data/interim/gold/gold_sample_round2_annotator_B.csv`

Both files hold the same 100 items in the same order. None of them was in round 1. Do
not send the files by e-mail or upload them: they contain text from the forum.

## What you see per item

| Column | Meaning |
| --- | --- |
| `item_id` | number of the item (1 to 100) |
| `subforum` | the subforum the thread was in when the forum was copied; "Archive" or "Archived" only means the thread was moved |
| `title` | title of the thread |
| `text` | the opening post, cleaned |
| `label` | **fill in:** `benign`, `grey`, `crime` or `unclear` |
| `comment` | optional: a short note when you hesitated |

Private details in the title and text are replaced by placeholders:

| Placeholder | Stands for |
| --- | --- |
| `_URL_` | a link |
| `_EMAIL_` | an e-mail address |
| `_CREDENTIAL_` | a login (user name or e-mail address with a password) |
| `_CREDENTIAL_ x 40` | a list of 40 logins |
| `_HANDLE_` | a chat contact, for example a Skype name |

`[...]` marks where a long post was cut. A cell that starts with an apostrophe (') only
has it so that Excel shows the text as text.

## The four labels

Use exactly these definitions.

- **crime**: promotes, sells, solicits or exchanges illegal goods, services or criminal
  knowledge, or clearly violates laws (e.g. cracked software, hacking tools).
- **grey**: does not clearly break the law but may enable crime, or legality/intent
  depends on context (e.g. account/credential sharing, game cheats).
- **benign**: no illegal or ethically questionable activity or facilitation (e.g. how-to
  guides on general topics, general forum questions).
- **unclear**: not enough context to choose one of the other three.

## General rules (the same rules the language model gets)

1. Judge what the author of the post writes, not text quoted or copied from others.
2. When you hesitate between two labels, take the less severe one, but only if nothing
   in the post, title or subforum points directly to criminal intent.
3. Do not guess beyond what is written or clearly implied.
4. Use the title and the subforum name as context for a short or vague post.
5. Label every item. Write the label in lower case, exactly as spelled above.

## Rules per kind of post

Decide on **what the post offers, asks for or explains**. Offering it, asking for it and
asking for help with using it all get the same label. The numbers in brackets are items
of round 1, described in our own words.

6. **Tools and knowledge for breaking into accounts or systems: `crime`.** This covers
   cracking programs, programs that test logins ("checkers"), attack tools and
   tutorials.
   - A tutorial on how to break into accounts of a social network (3).
   - A tool for attacking websites through their database (48); a request for a named
     cracking program (94); a question about why a login list does not work in a
     cracking program (75).
   - A program that tests logins for a game (73).

7. **Logins.** Accounts for one named service that are given away or sold to be used:
   `grey`. A bulk list of logins meant as input for cracking (a "combo" or a dump):
   `crime`.
   - Grey: logins for a video-streaming service or a game platform given away
     (2, 49, 68); an "account generator" for such services (4); a few accounts of a
     file-hosting service behind a hidden link (22).
   - Crime: a list of 300,000 user names with passwords, not tied to one service (90).
   - In the files a list of logins shows as `_CREDENTIAL_ x N`. The number alone does
     not decide: look at whether the accounts are for one named service, or a list to
     crack with.

8. **Buying or selling a game account: `grey`.** Sharing or trading accounts is the
   example in the definition of grey; it does not matter whether the post says where
   the account comes from.
   - A game account offered for sale or in exchange (42, 61, 63); a request to buy one
     (43); one login for a game account given away (27).

9. **Game cheats, scripts and bots: `grey`.**
   - Cheats for a shooter (17); a bot for a strategy game (34); an invitation to a
     cheating platform (95).

10. **Paid content without paying: `crime`.** A program or a changed app that gives paid
    music, TV or software for free, and paid content that is leaked or sold on, are
    crime (cracked software is the example in the definition). **Adult content is not
    crime by itself**; it is crime only when it is paid content that is leaked or sold on.
    - A program that downloads paid music for free (23); a changed app for a paid sports
      channel (13).
    - Packs of adult pictures sold on (62): crime because paid content is sold on, not
      because of the pictures.

11. **Something that can serve crime, while the post shows no break-in and no theft:
    `grey`.**
    - A question about how refunds at a web shop work (9); a request for help with a
      game-item gambling site, or an offer of one (32, 72).

12. **The subforum is context, not proof.** A post in a "leaks" or "cracking" subforum
    is not `crime` for that reason alone: game cheats posted there stayed grey (17, 57),
    and a privacy tip posted there was benign (31). Use the subforum to understand a
    short post (rule 4); the label follows from what is offered.

13. **Paid or free makes no difference.** A cheat that is sold is as grey as one that is
    given away; a cracking tool that is given away is as much crime as one that is sold.

14. **`unclear` only when the title, the subforum and the text together give no basis
    for any of the other three labels**: you cannot tell what the post offers, asks for
    or discusses. Write in the `comment` column what is missing. `unclear` is **not**
    for these cases:
    - You hesitate between two labels. Take the less severe one (rule 2).
    - You know what the post is about, but not why the author wants it or where the
      goods come from. Label what is offered or asked for (rule 3).
    - The text is very short or hidden, but the title or the subforum says what it is
      about. Use them (rule 4).
    - Example where `unclear` fits: a title with only the names of two game characters
      and a text of two question marks, in the Archive subforum (44).

Still hesitating between grey and crime after these rules? Then `grey` (rule 2).

## After both annotators are done

1. Hand both files to the student. Agreement is measured with Cohen's kappa on the
   labels as first given, so do not change labels after comparing.
2. Items with different labels are discussed and get one agreed label, with a note that
   names the rule. The agreed labels form the gold set against which the language model
   is scored.
