"""A tiny Uro language folder and round for the tests."""

import json
import tempfile
import unittest
from pathlib import Path

from uro_words.config import Folders
from uro_words.vocabulary import FULL_HEADER, LANGUAGES


def table(*rows):
    lines = ["| " + " | ".join(FULL_HEADER) + " |", "|" + "---|" * len(FULL_HEADER)]
    lines += ["| " + " | ".join([english, uro, "—"] + ["x"] * len(LANGUAGES)) + " |" for english, uro in rows]
    return "\n".join(lines) + "\n"


FILES = {
    "grammar/grammar.md": "# Grammar\n\n## 14. Reserved Function Words\n\n| Category | Forms |\n|---|---|\n"
                          "| Articles | `un`, `de` |\n\nAn example: `dom`.\n\n## 15. Summary\n",
    "basic/home.md": "# Home\n\n" + table(("bed", "bed"), ("house", "dom"), ("wine", "vin")),
    "verbs/verbs.md": table(("see", "vider")),
    "pronoun/personal_pronoun.md": "| English | Uro (M) | Uro (AI) |\n|---|---|---|\n| I | je | — |\n",
    "learn/texts.md": "| Uro | English |\n|---|---|\n| Je vider un dom. | I see a house. |\n",
    "learn/grammar.md": "`Je vider de dom`\n",
    "learn/words.md": "old\n",
    "texts/wine.md": "# Wine\n\n## Uro\n\nJe vider vin.\n\n## English\n\nI see wine.\n",
}


def entry(en="lamp", m="lampa", a1="svet", a2="lus", file="basic/home.md"):
    return {"en": en, "file": file, "m": m, "a1": a1, "a2": a2, "why": ["one", "two", "three"],
            "langs": {name: f"{en}-{name}" for name in LANGUAGES}}


def change(en, old, m, a1, file="basic/home.md"):
    """A change of an existing word; the current form is the second alternative."""
    return {"en": en, "file": file, "old": old, "m": m, "a1": a1, "a2": old, "why": ["one", "two", "three"]}


class SampleCase(unittest.TestCase):
    """Gives each test its own language folder, with Windows line endings in basic/home.md."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.uro = self.root / "uro"
        for rel, text in FILES.items():
            path = self.uro / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((text.replace("\n", "\r\n") if rel == "basic/home.md" else text).encode("utf-8"))
        self.folders = Folders(self.uro, self.uro)

    def write_batch(self, n, *words, folders=None):
        path = (folders or self.folders).out / f"proposals/0.6/b{n:02d}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"n": n, "words": words}), encoding="utf-8")
        return path

    def snapshot(self, folder=None):
        folder = folder or self.uro
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}
