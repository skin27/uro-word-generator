# Uro Word Generator

Creates new words for [Uro](https://github.com/skin27/uro), a constructed language for Europe, by the rules of the language.

AI proposes, a person decides. Claude Code proposes words in batches of ten, each with two alternatives, the matching words in 15 European languages and the reasons. You choose a form for each word in a local web page. The accepted words then go into the vocabulary tables of Uro.

## Setup

You need [Python](https://www.python.org/) 3.11 or newer; there are no packages to install. To propose new words you also need [Claude Code](https://claude.com/claude-code). Everything else works without it.

Clone the language and this repository next to each other:

```
git clone https://github.com/skin27/uro.git
git clone https://github.com/skin27/uro-word-generator.git
cd uro-word-generator
python -m uro_words lint
```

The last command checks the existing words. It should report 0 problems.

## Creating words

Each set of new words is a *round* with a name, such as `0.6`. Run all commands in the `uro-word-generator` folder.

1. **Propose.** Start Claude Code and ask for words:

   ```
   /uro-propose-words 50 words about cooking, round 0.6
   ```

   The proposals go into `proposals/0.6/` in the result folder. Claude checks them with `python -m uro_words check 0.6`.

2. **Review.** Open the review page and choose a form for each word, or type your own. A form that breaks a rule or is already taken shows a warning.

   ```
   python -m uro_words review 0.6
   ```

3. **Apply.** Add the reviewed words to the tables:

   ```
   python -m uro_words apply 0.6
   ```

   This also writes the decisions to `plans/review_0.6.md`, rebuilds `learn/words.md` and runs all checks. If a chosen form has a problem, nothing is written; change the word, or accept the form on purpose with `--allow FORM`. Batches you haven't reviewed yet are left for the next time.

Look at the changes with `git diff` in the Uro folder before you commit them.

A round can also change words that are in the tables already, for example after a spelling rule changed. The review page then marks the current form with *now*, so you can keep it. `apply` changes the form everywhere in the tables, also in compounds, and names the texts that still use the old one.

## Folders

| | Default | Option |
|---|---|---|
| Language folder, which is read | `uro`, next to this repository | `--uro FOLDER` |
| Result folder, which is written | the language folder | `--out FOLDER` |

The options work with every command. To set a folder permanently, create `config.local.toml` in this repository (git ignores it). Relative paths start from this repository:

```toml
uro = 'D:\languages\uro'
out = 'results'
```

With a separate result folder, the language folder is never changed. Changed files are written to the result folder under the same path, and later commands use those versions.

## Checking the language

| Command | What it does |
|---------|--------------|
| `python -m uro_words lint` | Checks all Uro words against the spelling rules |
| `python -m uro_words coverage` | Shows how many of the 1000 most common English words have a Uro word |
| `python -m uro_words coverage wordlists/ngsl2000.txt` | The same for the 2000 words of the New General Service List; `ngsl2800.txt` is the full list |
| `python -m uro_words coverage wordlists/basic850.txt` | The same for the 850 words of Basic English |
| `python -m uro_words coverage wordlists/tokipona120.txt` | The same for the main meanings of the 120 words of Toki Pona |
| `python -m uro_words coverage wordlists/swadesh207.txt` | The same for the Swadesh list, or any file with one word per line; `--missing` lists the missing words |
| `python -m uro_words kit` | Rebuilds `learn/words.md` and checks that the learning texts only use known words; `--check` writes nothing |

## Development

The code is in `uro_words/`, the review page in `web/review.html`, and the instructions for Claude Code in `.claude/skills/uro-propose-words/`. Run the tests with:

```
python -m unittest
```

The code is licensed under [Apache 2.0](LICENSE). The sources of the word lists are named at the top of each file in `wordlists/`. `wordlists/ngsl2000.txt` and `wordlists/ngsl2800.txt`, the New General Service List by Browne, Culligan and Phillips, and `wordlists/basic850.txt`, from Wiktionary, are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
