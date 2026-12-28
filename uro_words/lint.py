"""Check the Uro (M) forms in the vocabulary tables against the spelling rules.

Only the mechanical rules of grammar/pronunciation.md are checked:
- `c` only in `ch` (`cent` is the exception), no `q`, `x` or `y`, only the letters a to z.
- No `th`, `wh`, `ph` or `ck`, and no `zh`, because /ʒ/ is `z`.
- No `kw`, because *qu* is `ku`, unless two word parts meet. `kwestia` is the exception.
- No `-tion` or `-sion`, because the ending is `-zion`.
- No `-le` at the end of a word, because the ending is `-el`.
- No double letter, unless two word parts meet or the grammar names an exception (ALLOWED_DOUBLE).
- No two words that differ only by a double letter or by `w` / `v` (SOUND_ALIKE).
"""

import re

from .vocabulary import table_forms

# Two word parts meet: okt + ten, okt + ti. `zoo` has two syllables. `pizza` keeps its worldwide spelling.
ALLOWED_DOUBLE = {"oktten", "oktti", "pizza", "setten", "setti", "zoo"}

# The word class tells these apart (pronunciation.md, beginning).
SOUND_ALIKE = {frozenset(("win", "vin"))}

PATTERNS = [
    (r"c(?!h)", "`c` outside `ch`"),
    (r"[qxy]", "`q`, `x` or `y`"),
    (r"[^a-z]", "a letter outside a to z"),
    (r"th|wh|ph|ck", "`th`, `wh`, `ph` or `ck`"),
    (r"zh", "`zh`"),
    (r"[ts]ion", "`-tion` or `-sion`"),
    (r"[^aeiou]le$", "`-le` at the end"),
]


def check_form(form, words=()):
    """Return the rules that a single form breaks. `words` are the forms that a compound can consist of."""
    def inside_a_part(pattern):
        """Tell whether two letters are together inside a word part, and not where two parts meet."""
        joints = [match.start() + 1 for match in re.finditer(pattern, form)]
        return any(form[:i] not in words or not (form[i:] in words or form[i:] == "li") for i in joints)

    if form == "cent":  # the coin keeps its worldwide spelling, because `zent` is hundred
        return []
    broken = [message for pattern, message in PATTERNS if re.search(pattern, form)]
    if form != "kwestia" and inside_a_part("kw"):
        broken.append("`kw`")
    if form not in ALLOWED_DOUBLE and inside_a_part(r"(.)\1"):
        broken.append("double letter")
    return broken


def sound_alike(forms):
    """Return pairs of forms that can sound the same."""
    pairs = []
    for form in sorted(forms):
        for other in (re.sub(r"(.)\1", r"\1", form), form.replace("w", "v")):
            if other != form and other in forms and frozenset((form, other)) not in SOUND_ALIKE:
                pairs.append((form, other))
    return pairs


def run(folders):
    """Print the problems and return whether there are none."""
    forms = table_forms(folders)
    problems = 0
    for form in sorted(forms):
        for message in check_form(form, forms):
            english, path = sorted(forms[form])[0]
            print(f"{path}: {form} ({english}): {message}")
            problems += 1
    for form, other in sound_alike(forms):
        print(f"{form} and {other} can sound the same")
        problems += 1
    print(f"{len(forms)} forms checked, {problems} problems")
    return problems == 0
