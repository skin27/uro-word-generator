"""Put the reviewed words of a round into the vocabulary tables and the review log."""

import json

from . import coverage, kit, lint
from .proposals import Taken, check_words, choices_file, load_round
from .vocabulary import form_pattern, insert_row, replace_form, vocabulary_files

LOG_INTRO = """# Uro {name} review

A word-by-word review of round {name}, made with [uro-word-generator](https://github.com/skin27/uro-word-generator). For each new word, the proposed `Uro (M)` form is either kept or replaced. For a word that was in the tables already, *kept* and *changed* are about the form it had.

| Batch | English | Uro (M) | Decision |
|------:|---------|---------|----------|
"""


def _write_log(folders, name, batches):
    rel = f"plans/review_{name}.md"
    text = folders.read(rel).rstrip("\n") + "\n" if folders.find(rel).exists() else LOG_INTRO.format(name=name)
    for batch in batches:
        for entry, word in zip(batch.words, batch.choices["words"]):
            before = entry.get("old", word["m"])
            decision = "kept" if word["chosen"] == before else f"changed (was {before})"
            text += f"| {batch.n} | {word['en']} | {word['chosen']} | {decision} |\n"
    folders.write(rel, text)
    return rel


def _still_used(folders, old):
    """Return the texts and rule pages that use a form outside the vocabulary tables."""
    pattern = form_pattern(old, "(?:e?s)?")
    pages = ["README.md"] + [rel for folder in ("grammar", "learn", "texts") for rel in folders.markdown(folder)]
    return [rel for rel in pages if rel not in ("grammar/changelog.md", "learn/words.md")
            and folders.find(rel).exists() and pattern.search(folders.read(rel))]


def run(folders, name, allow=()):
    """Apply the saved choices and return whether everything is in order. Writes nothing on a problem."""
    batches = load_round(folders, name)
    waiting = [str(b.n) for b in batches if not b.choices]
    if waiting:
        print(f"Not reviewed yet, so left out: batch {', '.join(waiting)}")
    ready = [b for b in batches if b.choices and not b.applied]
    if not ready:
        print("Nothing to apply.")
        return True

    words = [(entry, [choice["chosen"]]) for b in ready for entry, choice in zip(b.words, b.choices["words"])]
    problems = check_words(words, Taken(folders), allow)
    if problems:
        print("\n".join(problems))
        print("Nothing written. Change these words in the review page, or accept a form on purpose with --allow FORM.")
        return False

    texts = {}
    new = [(entry, form) for entry, (form,) in words if "old" not in entry]
    changes = [(entry["old"], form) for entry, (form,) in words if form != entry.get("old", form)]
    for old, form in changes:
        for rel in vocabulary_files(folders):
            before = texts.get(rel) or folders.read(rel)
            after = replace_form(before, old, form)
            if after != before:
                texts[rel] = after
    for entry, form in new:
        rel = entry["file"]
        texts[rel] = insert_row(texts.get(rel) or folders.read(rel), entry["en"], form, entry["langs"])
    for rel, text in texts.items():
        folders.write(rel, text)
    log = _write_log(folders, name, ready)
    for batch in ready:
        batch.choices["applied"] = True
        folders.write(choices_file(name, batch.n), json.dumps(batch.choices, ensure_ascii=False, indent=1) + "\n")

    kept = sum(form == entry["m"] for entry, form in new)
    print(f"{len(new)} words added: {kept} kept, {len(new) - kept} changed")
    if len(new) < len(words):
        print(f"{len(changes)} words changed that were in the tables, {len(words) - len(new) - len(changes)} left as they were")
    print(f"Logged in {log}. Changed files are in {folders.out}: {', '.join(sorted(texts)) or 'no tables'}")
    for old, form in changes:
        pages = _still_used(folders, old)
        if pages:
            print(f"`{old}` is still in {', '.join(pages)}; change it to `{form}`")
    print()
    results = [lint.run(folders), coverage.run(folders), kit.run(folders)]
    return all(results)
