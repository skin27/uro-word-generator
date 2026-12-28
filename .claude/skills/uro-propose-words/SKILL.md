---
name: uro-propose-words
description: Propose new Uro words in rule-checked batches for a person to review. Use when the user asks for new Uro words, by number, topic or word list, or for more batches in a round.
argument-hint: "[number] words [about a topic | from a word list] [round, such as 0.6]"
---

# Propose Uro words

You propose; a person makes the final choice in the review page. Your output is a **round**: JSON batches of ten words, each with one proposed form, two alternatives and the reasons.

Run every command from the root of this repository. The language folder is `uro` in `config.local.toml`, or `../uro` without that setting. The result folder is `out` there, or the language folder. If the user names other folders, add `--uro` and `--out` to each command.

## 1. Read the rules

Read these in the language folder. They are the source of truth and change between versions:

- `README.md`, *Rules*: the order in which to look for a form (international, common root, familiar, English)
- `grammar/pronunciation.md`: spelling
- `grammar/word_formation.md`: affixes, adapting international words, making verbs, one form with several meanings
- `grammar/grammar.md`, *Reserved Function Words*

Done when you can say, for a verb and for an international noun, which section gives the form.

## 2. Choose the English words

- **Topic**: everyday words in that field that Uro lacks.
- **Word list**: `python -m uro_words coverage <file> --missing` lists what is missing.
- **Neither**: everyday words that Uro lacks, spread over several fields.

Leave out a word when a Uro word already has that meaning or a rule makes it (plurals, `-li` adverbs, `-or` agents). Search the tables for the meaning, not only for the English word. When another meaning of the word is already there, add a note: `bow (weapon)`.

Use the round name the user gave, otherwise the *Unreleased* version at the top of `grammar/changelog.md`. In an existing round, continue after its last batch and leave the existing batches as they are.

Done when you have the number of words the user asked for (100 by default). Tell the user which words you dropped and why.

## 3. Write the batches

Write `proposals/<round>/b01.json`, `b02.json`, … in the result folder, ten words each:

```json
{"n": 1, "words": [
 {"en": "kettle", "file": "basic/home.md",
  "m": "ketel", "a1": "chainik", "a2": "boler",
  "why": ["German Kessel, Dutch ketel, Swedish kittel, English kettle; double t becomes single",
          "Russian čajnik, Polish czajnik, Croatian čajnik",
          "French bouilloire, Italian bollitore; also close to English boiler"],
  "langs": {"Croatian": "čajnik", "Czech": "konvice", "Danish": "kedel", "Dutch": "ketel", "French": "bouilloire",
            "German": "Kessel", "Italian": "bollitore", "Polish": "czajnik", "Portuguese": "chaleira", "Romanian": "ceainic",
            "Russian": "чайник [čájnik]", "Serbian": "чајник [čajnik]", "Slovak": "kanvica", "Spanish": "hervidor", "Swedish": "kittel"}}
]}
```

- `en` is the table cell. Verbs have no *to*.
- `file` is the existing table where a reader would look for the word.
- `m` is your proposal; `a1` and `a2` come from other roots, so that the person has a real choice.
- `why` gives the source words behind each form, in the order `m`, `a1`, `a2`, and any spelling rule that changed them. Name only words that exist in that language.
- `langs` is the everyday word in each language, as in the neighbouring rows. Russian and Serbian are in Cyrillic with a transliteration in brackets.

What the reviewer has tended to choose so far:

- Uro should feel pan-European. When the language families tie, propose the Slavic form or a short, familiar English one before the Latin one.
- Make one of the three forms Slavic wherever a usable Slavic root exists.
- Prefer easy clusters: `skoda` was chosen over `shkoda`, `pseniza` over `psheniza`.

- For technology, tools and office words, propose the international or English form first (`printer`, `pasword`). Keep Slavic proposals for food, nature and the body (`kapusta`, `komar`).
- Prefer the spelling people know over the exact sound: `gin`, `budget`.

### Changing an existing word

When the user asks to change words that are in the tables, or a rule changed, write an entry with the current form in `old` and without `langs`:

```json
{"en": "receipt", "file": "basic/work.md", "old": "kvitanz",
 "m": "kuitanz", "a1": "bon", "a2": "kvitanz",
 "why": ["qu is always ku", "Dutch bon, German Bon", "the current form"]}
```

- `en` and `file` name the row. The change also reaches every other row and compound with that form.
- One of the three forms is the current one, so that the person can keep it.
- `why` names the rule that the current form breaks. Leave out a word when `plans/review_*.md` shows that the user chose the form on purpose, unless they ask for it.

After `apply`, change the texts and rule pages it names, then run `python -m uro_words kit --check`.

## 4. Check

```
python -m uro_words check <round>
```

Fix each reported word by choosing another form or another word. When a form shares its meaning on purpose, as *borrow* and *lend* do, ask the user before passing it with `--allow <form>`.

Done when it reports 0 problems.

## 5. Hand over

Give the user the round name, the number of words, and any choice you are unsure about. Then they run:

```
python -m uro_words review <round>
python -m uro_words apply <round>
```

`apply` changes the vocabulary tables, so run it only when the user asks. After it has run, offer to add the new words to the *Unreleased* section of `grammar/changelog.md`.
