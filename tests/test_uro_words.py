import contextlib
import http.client
import io
import json
import threading

from tests.sample import SampleCase, change, entry
from uro_words import apply, config, coverage, kit, lint, proposals, review
from uro_words.__main__ import main


def quietly(function, *args, **kwargs):
    """Return the result of a call and what it printed."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        result = function(*args, **kwargs)
    return result, output.getvalue()


def choose(folders, n, words, *forms):
    return review.save_choices(folders, "0.6", n, [{"en": w["en"], "chosen": f} for w, f in zip(words, forms)])


class FoldersTest(SampleCase):
    def load(self, uro=None, out=None, settings=None):
        path = self.root / "config.local.toml"
        if settings is not None:
            path.write_text(settings, encoding="utf-8")
        return config.load(uro, out, path)

    def test_result_folder_defaults_to_the_language_folder(self):
        folders = self.load(uro=self.uro)
        self.assertEqual(folders.out, self.uro.resolve())

    def test_config_file_is_relative_to_itself(self):
        folders = self.load(settings="uro = 'uro'\nout = 'results'")
        self.assertEqual((folders.uro, folders.out), (self.uro.resolve(), (self.root / "results").resolve()))

    def test_command_line_wins_over_the_config_file(self):
        folders = self.load(uro=self.uro, out=self.root / "flag", settings="uro = 'nowhere'\nout = 'results'")
        self.assertEqual((folders.uro, folders.out), (self.uro.resolve(), (self.root / "flag").resolve()))

    def test_missing_language_folder_says_how_to_get_it(self):
        with self.assertRaisesRegex(config.ConfigError, "(?s)git clone .*--uro") as caught:
            self.load(uro=self.root / "nowhere")
        self.assertIn("nowhere", str(caught.exception))

    def test_wrong_config_file(self):
        with self.assertRaisesRegex(config.ConfigError, "single quotes"):
            self.load(settings='uro = "D:\\uro"')
        with self.assertRaisesRegex(config.ConfigError, "unknown settings: output"):
            self.load(settings="output = 'x'")


class CheckTest(SampleCase):
    def problems(self, *words, allow=()):
        self.write_batch(1, *words)
        ok, output = quietly(proposals.run, self.folders, "0.6", allow)
        self.assertEqual(ok, "checked, 0 problems" in output)
        return output

    def test_good_word(self):
        self.assertIn("1 words in 1 batches checked, 0 problems", self.problems(entry()))

    def test_forms(self):
        for form, message in {
            "lampy": "has `q`, `x` or `y`",
            "lammpa": "has double letter",
            "dom": 'already means "house" (basic/home.md)',
            "de": "is a reserved function word",
            "bedd": "can sound the same as `bed`",
            "wider": "can sound the same as `vider`",
            "dom svet": "uses `svet`, which is not a Uro word yet",
            "Lampa": "has a letter outside a to z",
        }.items():
            with self.subTest(form):
                self.assertIn(f"lamp: `{form}` {message}", self.problems(entry(m=form)))
                self.assertIn(f"lamp: `{form}` {message}", self.problems(entry(a2=form)))

    def test_compound_of_known_words(self):
        self.assertIn("0 problems", self.problems(entry(m="dom vin")))
        self.assertIn("0 problems", self.problems(entry(m="dom vins")))

    def test_win_and_vin_are_the_documented_exception(self):
        self.assertIn("0 problems", self.problems(entry(m="win")))

    def test_same_form_twice_in_a_round(self):
        borrow, lend = entry("borrow", "leiher", "a", "b"), entry("lend", "leiher", "e", "f")
        self.assertIn('lend: `leiher` is also used for "borrow"', self.problems(borrow, lend))
        self.assertIn("0 problems", self.problems(borrow, lend, allow=["leiher"]))

    def test_english_word_that_is_covered(self):
        self.assertIn("House: already has a row: `dom`", self.problems(entry("House")))
        self.assertIn('"house" is already `dom`', self.problems(entry("house / home")))
        self.assertIn("0 problems", self.problems(entry("house (dynasty)")))
        self.assertIn("is in this round twice", self.problems(entry(), entry(m="lus", a2="lampa")))

    def test_options_and_file(self):
        self.assertIn("three forms must be different", self.problems(entry(a1="lampa")))
        for file in ("basic/none.md", "pronoun/personal_pronoun.md", "../secret.md", "grammar/grammar.md"):
            self.assertIn("is not a vocabulary file", self.problems(entry(file=file)))

    def test_compound_with_a_double_letter(self):
        self.assertIn("0 problems", self.problems(entry(m="beddom")))
        self.assertIn("has double letter", self.problems(entry(m="vinnom")))

    def test_change(self):
        self.assertIn("0 problems", self.problems(change("bed", "bed", "bedo", "krevat")))
        self.assertIn("0 problems", self.problems(change("bed", "bed", "beda", "bet")))
        self.assertIn('bed: `dom` already means "house"', self.problems(change("bed", "bed", "dom", "krevat")))
        self.assertIn("bed: the row has `bed`, not `lit`", self.problems(change("bed", "lit", "krevat", "beto")))
        self.assertIn("sofa: has no row in basic/home.md", self.problems(change("sofa", "sofa", "divan", "kanape")))

    def test_change_offers_the_current_form(self):
        word = change("bed", "bed", "krevat", "beto") | {"a2": "lit"}
        with self.assertRaisesRegex(proposals.RoundError, "one of the three forms must be the current form `bed`"):
            self.problems(word)

    def test_change_that_sounds_like_the_current_form(self):
        self.assertIn("0 problems", self.problems(change("wine", "vin", "win", "vino")))

    def test_malformed_files(self):
        no_dutch, pipe, two_reasons = entry(), entry(en="a | b"), entry()
        no_dutch["langs"]["Dutch"] = " "
        two_reasons["why"].pop()
        self.write_batch(1, no_dutch, pipe, two_reasons, "text")
        with self.assertRaises(proposals.RoundError) as caught:
            proposals.load_round(self.folders, "0.6")
        for text in ("word 1 (lamp): `langs` has no usable Dutch", "word 2 (a | b): `en` must be",
                     "word 3 (lamp): `why`", "word 4 (None): is not an object"):
            self.assertIn(text, str(caught.exception))

    def test_round_names(self):
        for name in ("..", "../0.6", "a/b", ""):
            with self.subTest(name), self.assertRaisesRegex(proposals.RoundError, "not a usable round name"):
                proposals.load_round(self.folders, name)
        with self.assertRaisesRegex(proposals.RoundError, "uro-propose-words"):
            proposals.load_round(self.folders, "0.7")


class ApplyTest(SampleCase):
    def setUp(self):
        super().setUp()
        self.words = [entry(), entry("door", "dver", "port", "tur"), entry("zebra", "zebra", "zeb", "zebro")]

    def apply(self, folders=None, **kwargs):
        return quietly(apply.run, folders or self.folders, "0.6", **kwargs)

    def test_rows_order_log_and_line_endings(self):
        self.write_batch(1, *self.words)
        choose(self.folders, 1, self.words, "lampa", "port", "zebrazo")
        ok, output = self.apply()
        self.assertTrue(ok, output)
        self.assertIn("1 kept, 2 changed", output)

        home = (self.uro / "basic/home.md").read_bytes().decode("utf-8")
        self.assertEqual(home.count("\r\n"), home.count("\n"))
        rows = [line.split("|")[1:4] for line in home.splitlines() if line.startswith("|")][2:]
        self.assertEqual([[c.strip() for c in row] for row in rows],
                         [["bed", "bed", "—"], ["door", "port", "—"], ["house", "dom", "—"],
                          ["lamp", "lampa", "—"], ["wine", "vin", "—"], ["zebra", "zebrazo", "—"]])
        self.assertIn("| door-Croatian | door-Czech |", home)

        log = (self.uro / "plans/review_0.6.md").read_text(encoding="utf-8")
        self.assertIn("| 1 | lamp | lampa | kept |\n| 1 | door | port | changed (was dver) |\n", log)

    def test_second_apply_adds_nothing(self):
        self.write_batch(1, *self.words)
        choose(self.folders, 1, self.words, "lampa", "dver", "zebra")
        self.apply()
        before = self.snapshot()
        ok, output = self.apply()
        self.assertTrue(ok)
        self.assertIn("Nothing to apply.", output)
        self.assertEqual(self.snapshot(), before)
        with self.assertRaisesRegex(proposals.RoundError, "already in the tables"):
            choose(self.folders, 1, self.words, "svet", "dver", "zebra")

    def test_problem_writes_nothing(self):
        self.write_batch(1, *self.words)
        choose(self.folders, 1, self.words, "lampa", "dom", "zebra")
        before = self.snapshot()
        ok, output = self.apply()
        self.assertFalse(ok)
        self.assertIn('door: `dom` already means "house"', output)
        self.assertEqual(self.snapshot(), before)
        ok, output = self.apply(allow=["dom"])
        self.assertTrue(ok, output)

    def test_batches_in_two_steps(self):
        self.write_batch(1, *self.words)
        table = entry("table", "tabel", "stol", "mesa")
        self.write_batch(2, table)
        choose(self.folders, 1, self.words, "lampa", "dver", "zebra")
        _, output = self.apply()
        self.assertIn("left out: batch 2", output)
        choose(self.folders, 2, [table], "stol")
        ok, output = self.apply()
        self.assertTrue(ok, output)
        log = (self.uro / "plans/review_0.6.md").read_text(encoding="utf-8")
        self.assertEqual(log.count("| Batch |"), 1)
        self.assertIn("| 2 | table | stol | changed (was tabel) |\n", log)

    def test_separate_result_folder(self):
        folders = config.Folders(self.uro, self.root / "results")
        before = self.snapshot()
        for n, word, form in ((1, self.words[0], "lampa"), (2, self.words[1], "dver")):
            self.write_batch(n, word, folders=folders)
            choose(folders, n, [word], form)
            ok, output = self.apply(folders)
            self.assertTrue(ok, output)
        self.assertEqual(self.snapshot(), before)
        home = folders.read("basic/home.md")
        self.assertRegex(home, r"\| lamp +\| lampa +\|")
        self.assertRegex(home, r"\| door +\| dver +\|")

    def test_changed_batch_after_review(self):
        self.write_batch(1, *self.words)
        choose(self.folders, 1, self.words, "lampa", "dver", "zebra")
        self.write_batch(1, *self.words[:2])
        with self.assertRaisesRegex(proposals.RoundError, "changed after the choices were saved"):
            apply.run(self.folders, "0.6")


class ChangeTest(SampleCase):
    def setUp(self):
        super().setUp()
        verbs = self.uro / "verbs/verbs.md"
        row = verbs.read_text(encoding="utf-8").splitlines()[-1]
        rows = [row.replace("| see | vider |", new)
                for new in ("| bedroom   | bed dom   |", "| rest | bed |", "| wed | bedo |")]
        verbs.write_text(verbs.read_text(encoding="utf-8") + "\n".join(rows) + "\n", encoding="utf-8")
        (self.uro / "texts/wine.md").write_text("# Wine\n\n## Uro\n\nDu beds.\n\n## English\n\nTwo beds.\n", encoding="utf-8")

    def apply(self, *words, forms):
        self.write_batch(1, *words)
        choose(self.folders, 1, words, *forms)
        return quietly(apply.run, self.folders, "0.6")

    def test_change_reaches_shared_forms_and_compounds(self):
        words = [change("bed", "bed", "krevat", "beto"), entry()]
        _, output = self.apply(*words, forms=["krevat", "lampa"])
        verbs = (self.uro / "verbs/verbs.md").read_text(encoding="utf-8")
        self.assertIn("| bedroom   | krevat dom |", verbs)
        self.assertIn("| rest | krevat |", verbs)
        self.assertIn("| wed | bedo |", verbs)
        self.assertRegex(self.folders.read("basic/home.md"), r"\| lamp +\| lampa +\|")
        self.assertIn("1 words added", output)
        self.assertIn("1 words changed", output)
        self.assertIn("`bed` is still in texts/wine.md", output)
        log = self.folders.read("plans/review_0.6.md")
        self.assertIn("| 1 | bed | krevat | changed (was bed) |\n| 1 | lamp | lampa | kept |\n", log)
        self.assertEqual(len(proposals.load_round(self.folders, "0.6")), 1)

    def test_keeping_the_current_form(self):
        before = self.snapshot()
        _, output = self.apply(change("bed", "bed", "krevat", "beto"), forms=["bed"])
        self.assertIn("0 words changed", output)
        self.assertNotIn("still in", output)
        self.assertEqual(self.snapshot()["basic/home.md"], before["basic/home.md"])
        self.assertIn("| 1 | bed | bed | kept |\n", self.folders.read("plans/review_0.6.md"))

    def test_problem_writes_nothing(self):
        words = [change("bed", "bed", "krevat", "beto")]
        self.write_batch(1, *words)
        choose(self.folders, 1, words, "dom")
        before = self.snapshot()
        self.assertFalse(quietly(apply.run, self.folders, "0.6")[0])
        self.assertEqual(self.snapshot(), before)


class ToolsTest(SampleCase):
    def test_lint_finds_a_broken_form(self):
        self.assertTrue(quietly(lint.run, self.folders)[0])
        home = self.uro / "basic/home.md"
        home.write_bytes(home.read_bytes().replace(b"| dom |", b"| domy |"))
        ok, output = quietly(lint.run, self.folders)
        self.assertFalse(ok)
        self.assertIn("domy (house): `q`, `x` or `y`", output)

    def test_lint_spelling_rules(self):
        for form, broken in {"etazh": ["`zh`"], "kwalita": ["`kw`"], "kwestia": [], "walkweg": [],
                             "beddom": [], "bedda": ["double letter"], "realli": [], "ralli": ["double letter"]}.items():
            with self.subTest(form):
                self.assertEqual(lint.check_form(form, {"bed", "dom", "walk", "weg", "real"}), broken)

    def test_kit_knows_participles_and_short_compounds(self):
        (self.uro / "learn/grammar.md").write_text("`Je vider vidado bedvin`\n", encoding="utf-8")
        self.assertTrue(quietly(kit.run, self.folders, only_check=True)[0])

    def test_kit_rejects_a_participle_that_keeps_the_verb_ending(self):
        (self.uro / "learn/grammar.md").write_text("`Je vider viderado`\n", encoding="utf-8")
        ok, output = quietly(kit.run, self.folders, only_check=True)
        self.assertFalse(ok)
        self.assertIn("viderado", output)

    def test_kit_knows_nouns_that_word_formation_makes(self):
        words = {"flor", "pot", "renter", "vider"}
        for word in ("rent", "rents", "florpot", "florpots"):
            with self.subTest(word):
                self.assertTrue(kit.is_known(word, words))
        for word in ("vided", "vidli", "florpotli", "potrenter"):
            with self.subTest(word):
                self.assertFalse(kit.is_known(word, words))

    def test_only_the_coin_keeps_a_c(self):
        self.assertEqual(lint.check_form("cent"), [])
        self.assertTrue(lint.check_form("center"))

    def test_adverbs_come_from_their_adjective(self):
        tables = {word: ("x", "basic/adjectives.md") for word in ("clear", "possible", "happy", "true", "full", "basic")}
        for adverb, adjective in {"clearly": "clear", "possibly": "possible", "happily": "happy", "truly": "true",
                                  "fully": "full", "basically": "basic", "family": None, "only": None}.items():
            with self.subTest(adverb):
                self.assertEqual(coverage.adverb_base(adverb, tables), adjective)

    def test_coverage_counts_a_skipped_word_once(self):
        home = self.uro / "basic/home.md"
        home.write_bytes(home.read_bytes().replace(b"| house |", b"| yard |"))
        words = self.root / "words.txt"
        words.write_text("# list\nyard\nbed\nthe\nlamp\n", encoding="utf-8")
        _, output = quietly(coverage.run, self.folders, words, show_missing=True)
        for line in ("Covered: 2 / 4 (50.0%)", "in vocabulary tables: 1", "by grammar rules:     1",
                     "Skipped on purpose: 1", "Missing: 1\n\nlamp\n"):
            self.assertIn(line, output)

    def test_kit_finds_an_unknown_word(self):
        self.assertTrue(quietly(kit.run, self.folders, only_check=True)[0])
        self.assertEqual((self.uro / "learn/words.md").read_text(), "old\n")
        (self.uro / "learn/grammar.md").write_text("`Je vider de kat`\n", encoding="utf-8")
        ok, output = quietly(kit.run, self.folders)
        self.assertFalse(ok)
        self.assertRegex(output, r"unknown: kat +grammar.md")
        self.assertIn("| house | dom |", (self.uro / "learn/words.md").read_text(encoding="utf-8"))

    def test_exit_codes(self):
        class Output(io.StringIO):
            def reconfigure(self, **kwargs):
                pass

        with contextlib.redirect_stdout(Output()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["lint", "--uro", str(self.uro)]), 0)
            self.assertEqual(main(["check", "0.6", "--uro", str(self.uro)]), 2)
            self.assertEqual(main(["lint", "--uro", str(self.root)]), 2)


class ReviewTest(SampleCase):
    def setUp(self):
        super().setUp()
        self.word = entry("tea", "chai", "te", "tei")
        self.word["langs"].update(Russian="чай / чаёк [čaj / čajók]")
        self.write_batch(1, self.word)
        server = review.make_server(self.folders, "0.6", 0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True).start()
        self.port = server.server_address[1]

    def ask(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(connection.close)
        connection.request(method, path, json.dumps(body) if body is not None else None,
                           {"Content-Type": "application/json"} if headers is None else headers)
        answer = connection.getresponse()
        return answer.status, answer.read()

    def test_page_and_round(self):
        status, page = self.ask("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"Uro word review", page)
        status, data = self.ask("GET", "/api/round")
        data = json.loads(data)
        self.assertEqual(data["choices"], {})
        word = data["batches"]["1"][0]
        self.assertEqual(word["s"], "tea-Polish / tea-Czech / čaj, čajók / tea-Croatian")

    def test_save_and_check(self):
        status, _ = self.ask("PUT", "/api/choices/1", {"words": [{"en": "tea", "m": "chai", "chosen": " te "}]})
        self.assertEqual(status, 200)
        saved = json.loads((self.uro / "proposals/0.6/choices/b01.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["words"], [{"en": "tea", "m": "chai", "chosen": "te"}])
        self.assertFalse(saved["applied"])
        status, data = self.ask("POST", "/api/check", {"form": "dom"})
        self.assertEqual(json.loads(data)["problems"], ['already means "house" (basic/home.md)'])
        status, data = self.ask("POST", "/api/check", {"form": "dom", "old": "dom"})
        self.assertEqual(json.loads(data)["problems"], [])

    def test_change_shows_the_current_form(self):
        self.write_batch(2, change("bed", "bed", "krevat", "beto"))
        _, data = self.ask("GET", "/api/round")
        word = json.loads(data)["batches"]["2"][0]
        self.assertEqual((word["old"], word["g"]), ("bed", "x / x / x / x"))

    def test_refused_requests(self):
        good = {"words": [{"en": "tea", "chosen": "te"}]}
        self.assertEqual(self.ask("PUT", "/api/choices/2", good)[0], 400)
        self.assertEqual(self.ask("PUT", "/api/choices/1", {"words": []})[0], 400)
        self.assertEqual(self.ask("PUT", "/api/choices/1", {"words": [{"en": "tea", "chosen": " "}]})[0], 400)
        self.assertEqual(self.ask("PUT", "/api/choices/1", good, {"Content-Type": "text/plain"})[0], 400)
        self.assertEqual(self.ask("GET", "/api/round", headers={"Host": "evil.example"})[0], 403)
        self.assertEqual(self.ask("GET", "/../README.md")[0], 404)
        self.assertFalse((self.uro / "proposals/0.6/choices").exists())
