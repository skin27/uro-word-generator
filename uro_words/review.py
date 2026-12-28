"""Serve the review page of a round on this computer.

The page (web/review.html) uses three addresses:
- GET /api/round: the batches and the saved choices.
- POST /api/check {"form", "old"}: why a typed form can't be used; `old` is the current form of an existing word.
- PUT /api/choices/<n> {"words": [{"en", "m", "chosen"}]}: save one batch.
"""

import json
import re
import webbrowser
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .config import APP
from .proposals import RoundError, Taken, choices_file, load_round

PAGE = APP / "web" / "review.html"
MAX_BODY = 1_000_000

FAMILIES = {
    "g": ("German", "Dutch", "Danish", "Swedish"),
    "s": ("Polish", "Czech", "Russian", "Croatian"),
    "r": ("French", "Italian", "Spanish", "Portuguese", "Romanian"),
}


def families(langs):
    """Return the words per language family; Russian is shown in its transliteration."""
    def short(words):
        latin = re.search(r"\[(.*?)\]", words)
        return (latin.group(1) if latin else words).replace(" / ", ", ")

    return {key: " / ".join(short(langs[name]) for name in names) for key, names in FAMILIES.items()}


def round_data(folders, name):
    batches = load_round(folders, name)
    return {
        "round": name,
        "batches": {b.n: [{key: w.get(key) for key in ("en", "m", "a1", "a2", "why", "old")} | families(w["langs"])
                          for w in b.words] for b in batches},
        "choices": {b.n: b.choices for b in batches if b.choices},
    }


def save_choices(folders, name, n, words):
    """Store the choices of one batch and return them. Raises RoundError when they don't fit the batch."""
    batch = next((b for b in load_round(folders, name) if b.n == n), None)
    if batch is None:
        raise RoundError(f"There is no batch {n}.")
    if batch.applied:
        raise RoundError(f"Batch {n} is already in the tables.")
    if not isinstance(words, list) or len(words) != len(batch.words):
        raise RoundError(f"Batch {n} needs a choice for each word.")
    saved = []
    for entry, word in zip(batch.words, words):
        chosen = word.get("chosen") if isinstance(word, dict) else None
        if not isinstance(chosen, str) or not chosen.strip() or word.get("en") != entry["en"]:
            raise RoundError(f"There is no choice for {entry['en']}.")
        saved.append({"en": entry["en"], "m": entry["m"], "chosen": " ".join(chosen.split())})
    choices = {"n": n, "savedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
               "applied": False, "words": saved}
    folders.write(choices_file(name, n), json.dumps(choices, ensure_ascii=False, indent=1) + "\n")
    return choices


def make_server(folders, name, port):
    """Return a server for the page; it only accepts requests from this computer."""
    taken = Taken(folders)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.answer(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif self.path == "/api/round":
                self.handle_api(lambda: round_data(folders, name))
            else:
                self.answer_json(404, {"error": "not found"})

        def do_POST(self):
            if self.path == "/api/check":
                self.handle_api(self.check)
            else:
                self.answer_json(404, {"error": "not found"})

        def do_PUT(self):
            match = re.fullmatch(r"/api/choices/(\d+)", self.path)
            if match:
                self.handle_api(lambda: save_choices(folders, name, int(match[1]), self.body().get("words")))
            else:
                self.answer_json(404, {"error": "not found"})

        def check(self):
            body = self.body()
            return {"problems": taken.form_problems(str(body.get("form", "")), body.get("old"))}

        def handle_api(self, action):
            # Another website in the same browser must not reach this server: its requests carry
            # another Host (DNS rebinding) or can't send JSON without permission.
            if self.headers.get("Host") not in self.server.hosts:
                self.answer_json(403, {"error": "only for this computer"})
                return
            try:
                self.answer_json(200, action())
            except RoundError as error:
                self.answer_json(400, {"error": str(error)})

        def body(self):
            length = int(self.headers.get("Content-Length") or 0)
            if self.headers.get("Content-Type") != "application/json" or length > MAX_BODY:
                raise RoundError("The request must be JSON.")
            try:
                data = json.loads(self.rfile.read(length))
            except ValueError as error:
                raise RoundError("The request must be JSON.") from error
            if not isinstance(data, dict):
                raise RoundError("The request must be a JSON object.")
            return data

        def answer_json(self, status, data):
            self.answer(status, json.dumps(data, ensure_ascii=False).encode("utf-8"), "application/json")

        def answer(self, status, content, kind):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    port = server.server_address[1]
    server.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    return server


def run(folders, name, port, open_browser=True):
    load_round(folders, name)
    try:
        server = make_server(folders, name, port)
    except OSError as error:
        raise RoundError(f"Can't use port {port} ({error.strerror}). Choose another one with --port.") from error
    address = f"http://127.0.0.1:{port}/"
    print(f"Review round {name} at {address} (Ctrl+C stops)", flush=True)
    if open_browser:
        webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print(f"When you are done: python -m uro_words apply {name}")
    return True
