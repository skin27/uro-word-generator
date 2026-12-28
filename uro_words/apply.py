"""Add the reviewed words of a round to the vocabulary tables and the review log."""

import json

from . import coverage, kit, lint
from .proposals import Taken, check_words, choices_file, load_round
from .vocabulary import insert_row

LOG_INTRO = """# Uro {name} review

A word-by-word review of the new words of round {name}, made with [uro-word-generator](https://github.com/skin27/uro-word-generator). For each word, the proposed `Uro (M)` form is either kept or replaced.

| Batch | English | Uro (M) | Decision |
|------:|---------|---------|----------|
"""


def _write_log(folders, name, batches):
    rel = f"plans/review_{name}.md"
    text = folders.read(rel).rstrip("\n") + "\n" if folders.find(rel).exists() else LOG_INTRO.format(name=name)
    for batch in batches:
        for word in batch.choices["words"]:
            decision = "kept" if word["chosen"] == word["m"] else f"changed (was {word['m']})"
            text += f"| {batch.n} | {word['en']} | {word['chosen']} | {decision} |\n"
    folders.write(rel, text)
    return rel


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
    for entry, (form,) in words:
        rel = entry["file"]
        texts[rel] = insert_row(texts.get(rel) or folders.read(rel), entry["en"], form, entry["langs"])
    for rel, text in texts.items():
        folders.write(rel, text)
    log = _write_log(folders, name, ready)
    for batch in ready:
        batch.choices["applied"] = True
        folders.write(choices_file(name, batch.n), json.dumps(batch.choices, ensure_ascii=False, indent=1) + "\n")

    changed = sum(choice["chosen"] != choice["m"] for b in ready for choice in b.choices["words"])
    print(f"{len(words)} words added to {', '.join(sorted(texts))}: {len(words) - changed} kept, {changed} changed")
    print(f"Logged in {log}. Changed files are in {folders.out}\n")
    results = [lint.run(folders), coverage.run(folders), kit.run(folders)]
    return all(results)
