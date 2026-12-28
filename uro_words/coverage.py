"""Measure how many words of an English word list have a Uro translation.

A word counts as covered when it is a head word of a cell in the `English`
column of a vocabulary table (see vocabulary.head_words).

Some words have no table row because a grammar rule covers them. They are
listed in GRAMMAR below. English adverbs in -ly are covered when their
adjective is in an adjectives table, because Uro makes them with -li
(grammar.md §6): clearly -> klar / klarli. Words that Uro leaves out on purpose
are in SKIPPED.
"""

from .config import WORDLISTS
from .vocabulary import table_words

DEFAULT_LIST = WORDLISTS / "top1000.txt"

# Words covered by a rule in grammar/grammar.md rather than by a table row.
GRAMMAR = {
    "a": "un (§2)",
    "the": "de (§2)",
    "be": "ar (§7)",
    "have": "haf (§7)",
    "will": "wil (§7)",
    "may": "kan (§7)",
    "child": "ninio (listed as children)",
    "others": "alters / alteri (plural of alter, §3)",
    "myself": "se (§4)",
    "yourself": "se (§4)",
    "himself": "se (§4)",
    "herself": "se (§4)",
    "itself": "se (§4)",
    "themselves": "se (§4)",
    "ourselves": "se (§4)",
    "self": "se (§4)",
    "shall": "wil (§7)",
    "neither": "not … not (§8)",
    "n't": "not (§8)",
    "unclear": "non-klar (word_formation.md §2)",
    "user": "uzor (word_formation.md §1)",
    "due": "debitado (word_formation.md §1)",
    "laughter": "rir (word_formation.md §3)",
    "payment": "pag (word_formation.md §3)",
    "improvement": "improv (word_formation.md §3)",
    "failure": "fail (word_formation.md §3)",
    "provision": "provid (word_formation.md §3)",
    "reader": "lezor (word_formation.md §1)",
    "speaker": "parlor (word_formation.md §1)",
    "investor": "investor (word_formation.md §1)",
    "driver": "konduzor (word_formation.md §1)",
    "visitor": "visitor (word_formation.md §1)",
    "actor": "aktor (word_formation.md §1)",
    "voter": "votor (word_formation.md §1)",
    "researcher": "reserchor (word_formation.md §1)",
    "employment": "emploj (word_formation.md §3)",
    "loan": "lend (word_formation.md §3)",
    "impossible": "non-posibel (word_formation.md §2)",
    "adviser": "rador (word_formation.md §1)",
    "employer": "emplojor (word_formation.md §1)",
    "producer": "produzor (word_formation.md §1)",
    "manufacturer": "produzor (word_formation.md §1)",
    "supplier": "livror (word_formation.md §1)",
    "winner": "winor (word_formation.md §1)",
    "creation": "kreazion (word_formation.md §5)",
    "complaint": "klag (word_formation.md §3)",
    "unable": "non-kapabel (word_formation.md §2)",
    "retire": "go in penzion (word_formation.md §5)",
    "so": "so (§6)",
    "better": "plus bon (§6)",
    "best": "de plus bon (§6)",
}

# American or informal words that a European language does not need.
SKIPPED = {
    "american", "congress", "democrat", "republican", "attorney", "yard",
    "pm", "mr", "mrs", "oh", "yeah", "ok",
}


def adverb_base(word, tables):
    """Return the adjective of an -ly adverb if it is in an adjectives table."""
    if not word.endswith("ly"):
        return None
    # clearly, possibly, happily, truly, fully, basically
    for base in (word[:-2], word[:-1] + "e", word[:-3] + "y", word[:-2] + "e", word[:-1], word[:-4]):
        if base in tables and "adjectives" in tables[base][1]:
            return base
    return None


def read_list(path):
    """Return the words of a word list: one per line, lines starting with # are ignored."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return [w.strip() for w in lines if w.strip() and not w.startswith("#")]


def run(folders, word_list=DEFAULT_LIST, show_missing=False):
    """Print how much of the word list is covered. Missing words are not a failure."""
    wanted = read_list(word_list)
    tables = table_words(folders)
    skipped = [w for w in wanted if w.lower() in SKIPPED]
    included = [w for w in wanted if w.lower() not in SKIPPED]
    in_tables = [w for w in included if w.lower() in tables]
    by_grammar = [w for w in included if w.lower() not in tables
                  and (w.lower() in GRAMMAR or adverb_base(w.lower(), tables))]
    covered = len(in_tables) + len(by_grammar)
    missing = [w for w in included if w.lower() not in tables and w not in by_grammar]

    print(f"Covered: {covered} / {len(wanted)} ({100 * covered / len(wanted):.1f}%)")
    print(f"  in vocabulary tables: {len(in_tables)}")
    print(f"  by grammar rules:     {len(by_grammar)}")
    print(f"Skipped on purpose: {len(skipped)}")
    print(f"Missing: {len(missing)}")
    if show_missing:
        print()
        print(" ".join(missing))
    return True
