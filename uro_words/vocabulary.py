"""Read and extend the vocabulary tables of the language folder."""

import re

VOCAB_DIRS = ["basic", "pronoun", "verbs", "numbers"]

LANGUAGES = ["Croatian", "Czech", "Danish", "Dutch", "French", "German", "Italian", "Polish",
             "Portuguese", "Romanian", "Russian", "Serbian", "Slovak", "Spanish", "Swedish"]
FULL_HEADER = ["English", "Uro (M)", "Uro (AI)"] + LANGUAGES


def split_row(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def is_separator(line):
    return set(line) <= set("|-: \t")


def vocabulary_files(folders):
    return [rel for folder in VOCAB_DIRS for rel in folders.markdown(folder)]


def rows(folders):
    """Yield (file, header, cells) for every data row of every table in the vocabulary folders."""
    for rel in vocabulary_files(folders):
        header = None
        for line in folders.read(rel).splitlines():
            if not line.startswith("|"):
                header = None
                continue
            cells = split_row(line)
            if header is None:
                header = cells
            elif not is_separator(line):
                yield rel, header, cells


def english_rows(folders):
    """Yield (file, english cell, uro cell) for the tables that start with an English column."""
    for rel, header, cells in rows(folders):
        if header[0].lower() == "english":
            yield rel, cells[0], cells[1]


def head_words(english):
    """Return the single English words that a table cell covers.

    `/` separates alternatives, text in parentheses is a note, and a leading
    `to ` is dropped. Phrases of more than one word cover nothing.
    """
    words = []
    for part in re.sub(r"\(.*?\)", " ", english).split("/"):
        part = re.sub(r"^to ", "", part.strip().lower())
        if part and " " not in part:
            words.append(part)
    return words


def table_words(folders):
    """Return {english word: (uro, file)} for all vocabulary tables; the first row wins."""
    words = {}
    for rel, english, uro in english_rows(folders):
        for word in head_words(english):
            words.setdefault(word, (uro, rel))
    return words


def table_forms(folders):
    """Return {uro form: set of (english, file)} for all single-word forms in the tables."""
    forms = {}
    for rel, header, cells in rows(folders):
        if "Uro (M)" not in header:
            continue
        row = dict(zip(header, cells))
        for form in re.split(r"[/,]", re.sub(r"\(.*?\)", " ", row["Uro (M)"])):
            form = form.strip(" -").lower()
            if form and form != "—" and " " not in form:
                forms.setdefault(form, set()).add((row.get("English", ""), rel))
    return forms


def full_rows(folders):
    """Return {(file, english cell in lower case): {column: text}} for all rows."""
    return {(rel, cells[0].lower()): dict(zip(header, cells)) for rel, header, cells in rows(folders)}


def form_pattern(form, endings=""):
    """Return a pattern for a Uro form as a whole word, also as part of a phrase."""
    return re.compile(rf"(?<![A-Za-z]){re.escape(form)}{endings}(?![A-Za-z])")


def replace_form(text, old, new):
    """Return the text with a form replaced in the `Uro (M)` column of every table."""
    pattern, lines, column = form_pattern(old), text.split("\n"), None
    in_table = False
    for i, line in enumerate(lines):
        if not line.startswith("|"):
            in_table = False
            continue
        if not in_table:
            in_table, header = True, split_row(line)
            column = header.index("Uro (M)") + 1 if "Uro (M)" in header else None
        elif column is not None and not is_separator(line):
            raw = line.split("|")
            if pattern.search(raw[column]):
                cell = pattern.sub(new, raw[column].strip())
                raw[column] = " " + cell.ljust(len(raw[column]) - 2) + " "
                lines[i] = "|".join(raw)
    return "\n".join(lines)


def reserved_words(folders):
    """Return the function words that grammar.md keeps for itself."""
    section = re.search(r"^## \d+\. Reserved Function Words\n(.*?)(?=^## |\Z)",
                        folders.read("grammar/grammar.md"), re.M | re.S)
    if not section:
        raise ValueError("grammar/grammar.md has no 'Reserved Function Words' section")
    table = [line for line in section.group(1).splitlines() if line.startswith("|")]
    return set(re.findall(r"`([a-z]+)`", "\n".join(table)))


def syllables(form):
    """Count the syllables: a diphthong (pronunciation.md) is one vowel."""
    return len(re.findall(r"ai|au|ei|eu|[aeiou]", form))


def _full_table(lines):
    """Return the index of the header of the first table with all 18 columns, or None."""
    return next((i for i, line in enumerate(lines)
                 if line.startswith("|") and split_row(line) == FULL_HEADER), None)


def takes_rows(text):
    """Tell whether a vocabulary file has a table that insert_row can extend."""
    return _full_table(text.split("\n")) is not None


def insert_row(text, english, uro, languages):
    """Return the text with a new row in alphabetical place. `languages` is {language: words}."""
    lines = text.split("\n")
    head = _full_table(lines)
    widths = [len(cell) - 2 for cell in lines[head].strip().strip("|").split("|")]
    cells = [english, uro, "—"] + [languages[name] for name in LANGUAGES]
    row = "| " + " | ".join(cell.ljust(width) for cell, width in zip(cells, widths)) + " |"
    at = head + 2
    while at < len(lines) and lines[at].startswith("|") and split_row(lines[at])[0].lower() < english.lower():
        at += 1
    return "\n".join(lines[:at] + [row] + lines[at:])
