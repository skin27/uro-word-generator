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
    "attraction": "atrakzion (word_formation.md §5)",
    "consumption": "konsumzion (word_formation.md §5)",
    "destruction": "destrukzion (word_formation.md §5)",
    "distribution": "distribuzion (word_formation.md §5)",
    "expansion": "ekspanzion (word_formation.md §5)",
    "invention": "invenzion (word_formation.md §5)",
    "approval": "aprob (word_formation.md §3)",
    "driving": "konduz (word_formation.md §3)",
    "hearing": "hor (word_formation.md §3)",
    "learning": "lern (word_formation.md §3)",
    "reading": "lez (word_formation.md §3)",
    "teaching": "instru (word_formation.md §3)",
    "writing": "skrib (word_formation.md §3)",
    "bent": "bendado (word_formation.md §1)",
    "broken": "brekado (word_formation.md §1)",
    "mixed": "miksado (word_formation.md §1)",
    "beauty": "beliti (word_formation.md §1)",
    "porter": "portor (word_formation.md §1)",
    "illegal": "non-legal (word_formation.md §2)",
    "nowhere": "nulwo (word_formation.md §3)",
    "ninth": "ninde (§12)",
    "boiling": "ke buler (§11)",
    "hanging": "ke viser (§11)",
    "waiting": "ke wait (§11)",
    "equate": "fakter egal",
    "unusual": "non-normal (word_formation.md §2)",
    "unlikely": "non-probabel (word_formation.md §2)",
    "unknown": "non-kenado (word_formation.md §2)",
    "unemployment": "non-emploj (word_formation.md §2)",
    "uncertainty": "non-zertaniti (word_formation.md §2)",
    "disagree": "not akorder",
    "partly": "in part",
    "aside": "a lado",
    "anymore": "not plus",
    "whenever": "kada temp ke",
    "wherever": "alwo ke",
    "forever": "pro sempre",
    "gradually": "poko a poko",
    "literally": "word per word",
    "sake": "pro",
    "weekly": "kada wik",
    "monthly": "kada monat",
    "hopefully": "je esperer",
    "surprisingly": "mit surpriz",
    "anxious": "haf angst",
    "ashamed": "haf sham",
    "strengthen": "fakter sterk",
    "behave": "konduzer se",
    "database": "data baza",
    "airline": "flug kompania",
    "rear": "za part",
    "wooden": "drevo (word_formation.md §3)",
    "golden": "gold (word_formation.md §3)",
    "newly": "novoli (§6)",
    "firmly": "solidli (§6)",
    "altogether": "totalli (§6)",
    "presumably": "probabelli (§6)",
    "achievement": "dostig (word_formation.md §3)",
    "recognition": "reken (word_formation.md §3)",
    "assistance": "help (word_formation.md §3)",
    "coverage": "kover (word_formation.md §3)",
    "resistance": "resist (word_formation.md §3)",
    "involvement": "involv (word_formation.md §3)",
    "exposure": "ekspos (word_formation.md §3)",
    "survival": "surviv (word_formation.md §3)",
    "measurement": "mezur (word_formation.md §3)",
    "announcement": "anunz (word_formation.md §3)",
    "maintenance": "manten (word_formation.md §3)",
    "implementation": "implement (word_formation.md §3)",
    "attachment": "atach (word_formation.md §3)",
    "preference": "prefer (word_formation.md §3)",
    "spare": "rezerv (word_formation.md §3)",
    "mixture": "miks (word_formation.md §3)",
    "stake": "del (word_formation.md §3)",
    "venture": "undernem (word_formation.md §3)",
    "adjust": "ajuster (word_formation.md §3)",
    "restrict": "limiter (word_formation.md §3)",
    "weigh": "peser (word_formation.md §3)",
    "divorce": "divorzer (word_formation.md §3)",
    "edit": "redakter (word_formation.md §3)",
    "characterize": "karakterizer (word_formation.md §5)",
    "specialize": "spezializer (word_formation.md §5)",
    "preparation": "preparazion (word_formation.md §5)",
    "distinction": "distinkzion (word_formation.md §5)",
    "satisfaction": "satisfakzion (word_formation.md §5)",
    "pollution": "poluzion (word_formation.md §5)",
    "extension": "ekstenzion (word_formation.md §5)",
    "invitation": "invitazion (word_formation.md §5)",
    "recovery": "rekuperazion (word_formation.md §5)",
    "permission": "permizion (word_formation.md §5)",
    "illustration": "ilustrazion (word_formation.md §5)",
    "promotion": "promozion (word_formation.md §5)",
    "celebration": "zelebrazion (word_formation.md §5)",
    "imagination": "imaginazion (word_formation.md §5)",
    "participation": "partizipazion (word_formation.md §5)",
    "possession": "posezion (word_formation.md §5)",
    "indication": "indikazion (word_formation.md §5)",
    "cooperation": "kolaborazion (word_formation.md §5)",
    "reflection": "reflekzion (word_formation.md §5)",
    "determination": "determinazion (word_formation.md §5)",
    "qualification": "kualifikazion (word_formation.md §5)",
    "registration": "registrazion (word_formation.md §5)",
    "excitement": "eksitazion (word_formation.md §5)",
    "confusion": "konfuzion (word_formation.md §5)",
    "height": "altiti (word_formation.md §1)",
    "poverty": "pobriti (word_formation.md §1)",
    "weakness": "slabiti (word_formation.md §1)",
    "pride": "stolziti (word_formation.md §1)",
    "stability": "stabiliti (word_formation.md §1)",
    "complexity": "kompleksiti (word_formation.md §1)",
    "happiness": "feliti (word_formation.md §1)",
    "darkness": "oskuriti (word_formation.md §1)",
    "pregnancy": "graviditi (word_formation.md §1)",
    "probability": "probabiliti (word_formation.md §1)",
    "agricultural": "agrikultural (word_formation.md §1)",
    "conventional": "konvenzional (word_formation.md §1)",
    "universal": "universal (word_formation.md §1)",
    "racial": "rasal (word_formation.md §1)",
    "experimental": "eksperimental (word_formation.md §1)",
    "institutional": "instituzional (word_formation.md §1)",
    "functional": "funkzional (word_formation.md §1)",
    "structural": "struktural (word_formation.md §1)",
    "psychological": "psichologik (word_formation.md §1)",
    "biological": "biologik (word_formation.md §1)",
    "theoretical": "teorik (word_formation.md §1)",
    "specialist": "spezialist (word_formation.md §1)",
    "analyst": "analist (word_formation.md §1)",
    "supporter": "suportor (word_formation.md §1)",
    "designer": "designor (word_formation.md §1)",
    "singer": "singor (word_formation.md §1)",
    "musician": "muzikor (word_formation.md §1)",
    "historian": "historikor (word_formation.md §1)",
    "buyer": "kupor (word_formation.md §1)",
    "publisher": "publikor (word_formation.md §1)",
    "maker": "produzor (word_formation.md §1)",
    "listener": "listenor (word_formation.md §1)",
    "holder": "holdor (word_formation.md §1)",
    "printer": "printor (word_formation.md §1)",
    "server": "servor (word_formation.md §1)",
    "summary": "resum (word_formation.md §3)",
    "incentive": "stimul (word_formation.md §3)",
    "perception": "perzepzion (word_formation.md §5)",
    "motivation": "motivazion (word_formation.md §5)",
    "composition": "kompozizion (word_formation.md §5)",
    "seldom": "rarli (§6)",
    "worse": "plus mal (§6)",
    "so": "so (§6)",
    "better": "plus bon (§6)",
    "best": "de plus bon (§6)",
}

# American or informal words that a European language does not need.
SKIPPED = {
    "american", "democrat", "republican", "attorney", "yard",
    "pm", "mr", "mrs", "yeah", "ok",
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
