"""Read the batches of a round and check them against the rules and the existing words.

A round lives in proposals/<round>/ in the result folder:
- bNN.json: {"n": 1, "words": [entry, ...]}, the proposals, usually ten per batch.
- choices/bNN.json: {"n", "savedAt", "applied", "words": [{"en", "m", "chosen"}]}, written by `review`.

An entry is
    {"en": "kettle", "file": "basic/home.md",
     "m": "ketel", "a1": "chainik", "a2": "boler",
     "why": ["reason for m", "reason for a1", "reason for a2"],
     "langs": {"Croatian": "čajnik", ..., "Swedish": "kittel"}}
where `m` is the proposed form, `a1` and `a2` are the alternatives, and `langs`
holds every column of vocabulary.LANGUAGES.

An entry with `"old": "kvitanz"` changes the form of an existing row instead of
adding one. One of its three forms is the current form, so that a person can
keep it. It has no `langs`: load_round takes them from the row.
"""

import json
import re
from dataclasses import dataclass

from .lint import SOUND_ALIKE, check_form
from .vocabulary import (LANGUAGES, english_rows, form_pattern, full_rows, head_words, reserved_words,
                         table_forms, table_words, takes_rows, vocabulary_files)


class RoundError(Exception):
    """The files of a round are missing or malformed. The message is for the user."""


@dataclass
class Batch:
    n: int
    words: list
    choices: dict | None

    @property
    def applied(self):
        return bool(self.choices and self.choices["applied"])


def choices_file(name, n):
    return f"proposals/{name}/choices/b{n:02d}.json"


def _read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise RoundError(f"{path} is not valid JSON: {error}") from error


def _entry_problems(entry):
    """Return what is wrong with the shape of one entry."""
    if not isinstance(entry, dict):
        return ["is not an object"]

    def is_cell(value):
        return isinstance(value, str) and value.strip() and not re.search(r"[|\r\n]", value)

    problems = [f"`{key}` must be text without `|` or line breaks"
                for key in ("en", "file", "m", "a1", "a2") if not is_cell(entry.get(key))]
    why = entry.get("why")
    if not (isinstance(why, list) and len(why) == 3 and all(isinstance(w, str) and w.strip() for w in why)):
        problems.append("`why` must be a list of three reasons")
    if "old" in entry:
        if entry["old"] not in (entry.get("m"), entry.get("a1"), entry.get("a2")):
            problems.append(f"one of the three forms must be the current form `{entry['old']}`")
        return problems
    langs = entry.get("langs")
    if not isinstance(langs, dict):
        return problems + ["`langs` must be an object"]
    problems += [f"`langs` has no usable {name}" for name in LANGUAGES if not is_cell(langs.get(name))]
    problems += [f"`langs` has an unknown column {name}" for name in langs if name not in LANGUAGES]
    return problems


def load_round(folders, name):
    """Return the batches of a round in order. Raises RoundError when a file is malformed."""
    if not re.fullmatch(r"\w[\w.-]*", name):
        raise RoundError(f"`{name}` is not a usable round name. Use letters, digits, `.`, `-` and `_`, such as 0.6.")
    folder = folders.out / "proposals" / name
    paths = {int(p.stem[1:]): p for p in folder.glob("b*.json") if re.fullmatch(r"b\d+", p.stem)}
    if not paths:
        raise RoundError(f"No batches in {folder}. Make them in Claude Code with /uro-propose-words.")
    batches, problems, current = [], [], None
    for n, path in sorted(paths.items()):
        data = _read_json(path)
        words = data.get("words") if isinstance(data, dict) else None
        if not isinstance(words, list) or not words or data.get("n") != n:
            problems.append(f"{path.name}: must be an object with \"n\": {n} and a list of \"words\"")
            continue
        for i, entry in enumerate(words, 1):
            label = entry.get("en") if isinstance(entry, dict) else None
            problems += [f"{path.name}, word {i} ({label}): {p}" for p in _entry_problems(entry)]
        for entry in words:
            if isinstance(entry, dict) and "old" in entry:
                current = current or full_rows(folders)
                row = current.get((entry.get("file"), str(entry.get("en")).lower()), {})
                entry["langs"] = {language: row.get(language, "—") for language in LANGUAGES}
        chosen = folders.out / choices_file(name, n)
        choices = _read_json(chosen) if chosen.exists() else None
        if choices and [w["en"] for w in choices["words"]] != [w.get("en") for w in words if isinstance(w, dict)]:
            problems.append(f"{path.name}: the words changed after the choices were saved. "
                            f"Delete {chosen} and review the batch again")
        batches.append(Batch(n, words, choices))
    if problems:
        raise RoundError("\n".join(problems))
    return batches


def _sound(form):
    """Return a key that is equal for forms that can sound the same (see lint.sound_alike)."""
    return re.sub(r"(.)\1", r"\1", form).replace("w", "v")


class Taken:
    """The Uro forms and English words that are already in use."""

    def __init__(self, folders):
        self.rows = {(rel, english.lower()): uro for rel, english, uro in english_rows(folders)}
        self.forms = table_forms(folders)
        self.reserved = reserved_words(folders)
        self.english = {english.lower(): uro for _, english, uro in english_rows(folders)}
        self.words = table_words(folders)
        self.files = {rel for rel in vocabulary_files(folders) if takes_rows(folders.read(rel))}
        self.sounds = {}
        for form in self.forms:
            self.sounds.setdefault(_sound(form), set()).add(form)

    def form_problems(self, form, old=None):
        """Return why a form can't be used for a new word, or instead of the form `old`."""
        parts = form.split()
        if form == old:
            return []
        if not parts:
            return ["is empty"]
        problems = [f"has {message}" for part in parts for message in check_form(part, self.forms)]
        if len(parts) > 1:
            known = self.forms.keys() | self.reserved
            # A part can be a plural, as in `som temps`.
            return problems + [f"uses `{part}`, which is not a Uro word yet" for part in parts
                               if part not in known and part.removesuffix("s") not in known]
        if form in self.forms:
            english, rel = sorted(self.forms[form])[0]
            problems.append(f'already means "{english}" ({rel})')
        elif form in self.reserved:
            problems.append("is a reserved function word")
        problems += [f"can sound the same as `{other}`" for other in sorted(self.sounds.get(_sound(form), ()))
                     if other not in (form, old) and frozenset((form, other)) not in SOUND_ALIKE]
        return problems

    def row_problems(self, entry):
        """Return why an existing word can't be changed."""
        uro = self.rows.get((entry["file"], entry["en"].lower()))
        if uro is None:
            return [f"has no row in {entry['file']}"]
        return [] if form_pattern(entry["old"]).search(uro) else [f"the row has `{uro}`, not `{entry['old']}`"]

    def english_problems(self, english):
        """Return why an English word doesn't need a new row."""
        if english.lower() in self.english:
            return [f"already has a row: `{self.english[english.lower()]}`"]
        if "(" in english:
            return []
        return [f'"{word}" is already `{self.words[word][0]}` ({self.words[word][1]}); '
                f"if this is another meaning, add a note: `{word} (…)`"
                for word in head_words(english) if word in self.words]


def check_words(words, taken, allow=()):
    """Return the problems of [(entry, forms)]; the first form is the one that goes into the tables."""
    problems, first_use, sounds, english = [], {}, {}, set()
    for entry, forms in words:
        old = entry.get("old")
        found = taken.row_problems(entry) if old else taken.english_problems(entry["en"])
        if entry["en"].lower() in english:
            found.append("is in this round twice")
        english.add(entry["en"].lower())
        if not old and entry["file"] not in taken.files:
            found.append(f"`{entry['file']}` is not a vocabulary file with all language columns")
        if len(set(forms)) != len(forms):
            found.append("the three forms must be different")
        for form in forms:
            if form not in allow:
                found += [f"`{form}` {problem}" for problem in taken.form_problems(form, old)]
        main = forms[0]
        if main not in allow:
            if main in first_use:
                found.append(f'`{main}` is also used for "{first_use[main]}" in this round')
            elif _sound(main) in sounds:
                found.append(f"`{main}` can sound the same as `{sounds[_sound(main)]}` in this round")
        first_use.setdefault(main, entry["en"])
        sounds.setdefault(_sound(main), main)
        problems += [f"{entry['en']}: {problem}" for problem in found]
    return problems


def run(folders, name, allow=()):
    """Check the batches that aren't applied yet; print the problems and return whether there are none."""
    batches = [b for b in load_round(folders, name) if not b.applied]
    words = [(w, [w["m"], w["a1"], w["a2"]]) for b in batches for w in b.words]
    problems = check_words(words, Taken(folders), allow)
    for problem in problems:
        print(problem)
    print(f"{len(words)} words in {len(batches)} batches checked, {len(problems)} problems")
    return not problems
