# Private details masked in the label text (Step 2)

Written by `src/02e_label_text_check.py`. Title and text of all 121,251 initial thread posts of the observed period, after `label_text.prepare_label_text` (masking version 3). A post counts for a placeholder when it occurs at least once in its title or text.

| placeholder | initial posts | % of initial posts |
| --- | --- | --- |
| _URL_ | 44,240 | 36.5 |
| _EMAIL_ | 1,201 | 1.0 |
| _CREDENTIAL_ | 14,144 | 11.7 |
| _HANDLE_ | 2,544 | 2.1 |
| _IP_ | 1,218 | 1.0 |

- Initial posts with at least one masked login, chat contact or IP address: 17,496 (14.4%).
- Logins masked in total: 1,161,715; IP addresses masked in total: 1,246,375. A row of them is shown as `_CREDENTIAL_ x N` or `_IP_ x N`.

| number masked in the post | posts with logins | posts with IP addresses |
| --- | --- | --- |
| 1 | 5,260 | 173 |
| 2 to 9 | 3,329 | 113 |
| 10 to 99 | 3,365 | 202 |
| 100 to 999 | 1,935 | 404 |
| 1,000 or more | 255 | 326 |

- Chat services looked for: skype, discord, icq, telegram, kik, jabber, xmpp, msn, whatsapp, wickr, snapchat, viber.
- Posts whose masked logins all lie beyond the cut at 2,000 characters (the placeholder is then not in the text that is sent): 334.

## What is left after the masking

- Initial posts that still contain something of the form `name@word`: 7.
- Initial posts that still contain four numbers with dots (`1.0.0.8`): 891. A single one without a port is only masked when it does not look like a version number.
- Initial posts that still contain two or more `word:value` pairs with a digit in a row (mostly settings such as `Level:30`; a login list would look the same): 60.
- Initial posts that name a chat service without a masked contact: 1,962.

## Limits

- The patterns are rules of thumb. A login written in another form (for example user name and password on separate lines without a colon, or inside a picture or a linked file) is not found. A single `name:password` without a digit in the password is not masked, because it cannot be told apart from an ordinary `word:value`.
- A single `word: value9` that is not a login is sometimes masked as `_CREDENTIAL_` (for example account details such as points or a balance). Words that clearly are not account details are excluded (`CREDENTIAL_LABEL_WORDS` in `src/config.py`).
- IPv6 addresses are not masked. A single IPv4 address without a port is left alone when fewer than two of its four numbers have two digits, or when a word such as `version` stands in front of it, because version numbers have the same form.
- A chat contact is only found directly after the name of the service. 1,962 initial posts name a chat service without a masked contact. Most of them only mention the service, but a contact written in an unusual way would be among them.
