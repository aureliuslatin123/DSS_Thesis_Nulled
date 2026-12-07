"""The text of an initial post as it is shown to the annotators and sent to the LLM.

Private details are replaced by placeholders before any text leaves the machine:

  _URL_          a link                                  (as in Hoheisel et al. 2026)
  _EMAIL_        an e-mail address                       (as in Hoheisel et al. 2026)
  _CREDENTIAL_   a login: "name:password", "e-mail:password", "Username: .. Password: .."
                 Several in a row become "_CREDENTIAL_ x N", so a list of 500 logins
                 stays visible as a list without showing one of them.
  _HANDLE_       a chat contact: the name or number after Skype, Discord, ICQ, Telegram, ...
  _IP_           an IP address, with or without a port; several in a row become "_IP_ x N"

The masking has versions, because annotation rounds were drawn at different moments:
  version 1   _URL_ and _EMAIL_ only                       (annotation round 1)
  version 2   + _CREDENTIAL_ and _HANDLE_
  version 3   + _IP_, and e-mail addresses written without a full domain ("name@word")
Text for an API is always prepared with the latest version (config.LABEL_TEXT_VERSION).

The patterns are rules of thumb. They cannot find every login or contact, and they
sometimes replace an ordinary "word:value". Counts are in results/label_text_masking.md
(written by 02e_label_text_check.py).
"""

import re

from config import CHAT_SERVICES, CREDENTIAL_LABEL_WORDS, LABEL_TEXT_VERSION

URL_PATTERN = re.compile(r"(?:https?://|www\.)\S+", flags=re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

# ---- Credentials -------------------------------------------------------------------------
_EMAIL = EMAIL_PATTERN.pattern
# A user name: 3 to 32 characters with at least one letter (so "1.2.3.4:8080" in a proxy
# list is not a login), and not a common label word such as "price" or "version".
_NOT_A_LABEL = r"(?!(?i:" + "|".join(sorted(CREDENTIAL_LABEL_WORDS)) + r") ?[:;|])"
_HAS_A_LETTER = r"(?=[0-9._-]*[A-Za-z])"
_NAME = _NOT_A_LABEL + _HAS_A_LETTER + r"[A-Za-z0-9][A-Za-z0-9._-]{2,31}"
_PASSWORD = r"[^\s:;|\[\]]{4,32}"               # a password: 4 to 32 characters, no space
_MORE = r"(?::[^\s:;|\[\]]{1,64}){0,3}"         # up to 3 more fields: "name:password:level"
_START = r"(?<![\w@.:/_-])"                     # the pair starts a word (also right after "[hide]")
_END = r"(?![^\s\[])"                           # the pair ends a word (also right before "[/hide]")

# 1. "Username: john Password: secret" (also login/e-mail/account ... pass/pw/pwd), and a
#    password on its own ("password: secret"). "usuario" and "senha" are the Portuguese words.
KEYED_PATTERN = re.compile(
    r"\b(?:(?:user(?:name)?|usuario|login|e-?mail|acc(?:ount)?|id)\s*[:=]\s*\S+\s*(?:[|,;/&-]|and)?\s*)?"
    r"(?:pass(?:word)?|pw|pwd|senha)\s*[:=]\s*\S+", flags=re.IGNORECASE)
# 2. "name:password" or "e-mail:password" without spaces, the format of login lists.
PAIR = rf"{_START}(?:{_EMAIL}[:;|]|{_NAME}:){_PASSWORD}{_MORE}{_END}"
PAIR_RUN_PATTERN = re.compile(rf"{PAIR}(?:\s+{PAIR})+")          # two or more pairs in a row
PAIR_PATTERN = re.compile(PAIR)
# 3. One pair on its own, also with a space around the colon ("name : password").
SINGLE_PATTERN = re.compile(rf"{_START}({_EMAIL}|{_NAME}) ?[:;|] ?({_PASSWORD}){_MORE}{_END}")
# 4. A list of "e-mail password" with only a space in between, two or more in a row.
SPACE_PAIR = rf"{_START}{_EMAIL}\s+(?!\S*@){_PASSWORD}{_END}"
SPACE_PAIR_RUN_PATTERN = re.compile(rf"{SPACE_PAIR}(?:\s+{SPACE_PAIR})+")
SPACE_PAIR_PATTERN = re.compile(SPACE_PAIR)
# Several placeholders in a row are counted.
CREDENTIAL_RUN_PATTERN = re.compile(r"_CREDENTIAL_(?:[\s|,;]+_CREDENTIAL_)+")

# ---- Chat handles ------------------------------------------------------------------------
_SERVICE = r"(?<![\w@.-])(?:" + "|".join(CHAT_SERVICES) + r")\b"     # not the "msn" in "name@msn.com"
# "Skype: name", "skype; name", "ICQ = 123456", "telegram > @name", "Discord - name" (dash
# with spaces).
HANDLE_AFTER_SIGN_PATTERN = re.compile(
    rf"({_SERVICE}(?:\s+(?:id|name|username|user|is|me|contact))?(?:\s*[:;=>]+\s*|\s+-+\s+))@?\S{{3,40}}",
    flags=re.IGNORECASE)
# "skype id somename", "skype name is somename": the word after "id", "name" or "username".
HANDLE_AFTER_WORD_PATTERN = re.compile(
    rf"({_SERVICE}\s+(?:id|name|username)\s+(?:is\s+)?)@?[\w.:-]{{3,40}}", flags=re.IGNORECASE)
# "skype name_99", "skype (name_99)", "skype/name99": no sign and no such word, so only when
# the next word looks like a user name or number (it contains a digit, an underscore or a
# dot inside the word) and not like an ordinary word.
HANDLE_AFTER_SPACE_PATTERN = re.compile(
    rf"({_SERVICE}[\s(\[/-]{{1,4}}(?:is\s+)?)@?(?=[\w.:-]*(?:[\d_]|\.\w))[\w.:-]{{4,40}}",
    flags=re.IGNORECASE)
DISCORD_TAG_PATTERN = re.compile(r"(?<![\w#])[A-Za-z0-9._]{2,32}#\d{4}\b")     # name#1234


# ---- IP addresses (version 3) ------------------------------------------------------------
_NUMBER = r"(?:25[0-5]|2[0-4]\d|1?\d?\d)"                              # 0 to 255
_IP = rf"(?<![\w.])(?:{_NUMBER}\.){{3}}{_NUMBER}(?!\w|\.\d)"            # four numbers with dots
# "1.2.3.4:8080", and "1.2.3.4:8080:user:password" (a proxy with its login).
IP_WITH_PORT_PATTERN = re.compile(_IP + r":\d{1,5}(?::[^\s:\[\]]{1,64}:[^\s:\[\]]{1,64})?")
IP_RUN_PATTERN = re.compile(rf"{_IP}(?:[\s,;|]+{_IP})+")             # two or more addresses in a row
IP_PATTERN = re.compile(_IP)
IP_PLACEHOLDER_RUN_PATTERN = re.compile(r"_IP_(?:[\s,;|]+_IP_)+")
VERSION_WORD_PATTERN = re.compile(r"(?:\bv|\bver|version|build|patch|update)[.:]?\s*$", flags=re.IGNORECASE)
# ---- E-mail addresses without a full domain, and what is left behind them (version 3) ---
LOOSE_EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]{2,}@[A-Za-z0-9-]{2,}(?:\.[A-Za-z0-9-]+)*")
EMAIL_WITH_PASSWORD_PATTERN = re.compile(r"_EMAIL_[:;|][^\s:;|\[\]]{3,}")     # "_EMAIL_:password"


def is_single_ip(match):
    """Is one address on its own, without a port, an IP address and not a version number?
    Version numbers such as 1.0.0.8 have the same form. An address counts when at least
    two of its four numbers have two or more digits and no word such as "version" or
    "v" stands right in front of it."""
    numbers = match.group().split(".")
    before = match.string[max(0, match.start() - 12): match.start()]
    return sum(len(number) >= 2 for number in numbers) >= 2 and not VERSION_WORD_PATTERN.search(before)


def mask_ips(text):
    """Replace IP addresses by _IP_, and a row of them by "_IP_ x N"."""
    text = IP_WITH_PORT_PATTERN.sub("_IP_", text)
    text = IP_RUN_PATTERN.sub(lambda run: IP_PATTERN.sub("_IP_", run.group()), text)
    text = IP_PATTERN.sub(lambda ip: "_IP_" if is_single_ip(ip) else ip.group(), text)
    return IP_PLACEHOLDER_RUN_PATTERN.sub(lambda run: f"_IP_ x {run.group().count('_IP_')}", text)


def is_single_credential(name, password):
    """Is one "name:password" pair a login, and not an ordinary "word:value"?
    An e-mail address in front always counts. Otherwise the password must contain a
    digit and must not be a price. (Common label words such as "price" are already
    excluded by the pattern.)"""
    if EMAIL_PATTERN.fullmatch(name):
        return True
    if EMAIL_PATTERN.fullmatch(password):      # "contact:someone@mail.com" is an address, not a login
        return False
    if password[0] in "$\u20ac\u00a3":          # "plastic: $5" (dollar, euro or pound sign) is a price
        return False
    return any(character.isdigit() for character in password)


def mask_credentials(text):
    """Replace logins by _CREDENTIAL_, and a row of logins by "_CREDENTIAL_ x N"."""
    text = KEYED_PATTERN.sub("_CREDENTIAL_", text)
    text = PAIR_RUN_PATTERN.sub(lambda run: PAIR_PATTERN.sub("_CREDENTIAL_", run.group()), text)
    text = SPACE_PAIR_RUN_PATTERN.sub(lambda run: SPACE_PAIR_PATTERN.sub("_CREDENTIAL_", run.group()), text)
    text = SINGLE_PATTERN.sub(
        lambda pair: "_CREDENTIAL_" if is_single_credential(pair.group(1), pair.group(2)) else pair.group(),
        text)
    return count_credential_runs(text)


def count_credential_runs(text):
    """Several _CREDENTIAL_ in a row become "_CREDENTIAL_ x N"."""
    return CREDENTIAL_RUN_PATTERN.sub(lambda run: f"_CREDENTIAL_ x {run.group().count('_CREDENTIAL_')}", text)


def mask_handles(text):
    """Replace the contact name or number after a chat service by _HANDLE_."""
    text = HANDLE_AFTER_SIGN_PATTERN.sub(r"\1_HANDLE_", text)
    text = HANDLE_AFTER_WORD_PATTERN.sub(r"\1_HANDLE_", text)
    text = HANDLE_AFTER_SPACE_PATTERN.sub(r"\1_HANDLE_", text)
    return DISCORD_TAG_PATTERN.sub("_HANDLE_", text)


def prepare_label_text(text, max_chars, version=LABEL_TEXT_VERSION):
    """Text of an initial post (or its title) as shown to the annotators and the LLM.

    The private details listed at the top of this file are replaced by placeholders.
    Texts longer than max_chars are cut and marked with [...].

    `version` is only passed to rebuild the text of an earlier annotation round (see the
    top of this file). Text for an API always uses the default, the latest version.
    """
    text = URL_PATTERN.sub("_URL_", text or "")
    if version >= 3:
        text = mask_ips(text)             # before the logins: "1.2.3.4:8080:user:password" is a proxy
    if version >= 2:
        text = mask_handles(text)         # before the logins, so "Skype: name99" is not read as a login
        text = mask_credentials(text)     # before the e-mail step: "e-mail:password" needs the address
    text = EMAIL_PATTERN.sub("_EMAIL_", text)
    if version >= 3:
        text = LOOSE_EMAIL_PATTERN.sub("_EMAIL_", text)
        text = count_credential_runs(EMAIL_WITH_PASSWORD_PATTERN.sub("_CREDENTIAL_", text))
    if len(text) > max_chars:
        text = text[:max_chars].rstrip() + " [...]"
    return text
