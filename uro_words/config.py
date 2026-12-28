"""Find the language folder (read) and the result folder (written).

Each folder comes from the command line, else from config.local.toml in the
root of this repository, else from the default: the language is in ../uro, and
results go into the language folder itself.
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

APP = Path(__file__).resolve().parent.parent
CONFIG = APP / "config.local.toml"
WORDLISTS = APP / "wordlists"


class ConfigError(Exception):
    """A folder is missing or the config file is wrong. The message is for the user."""


@dataclass(frozen=True)
class Folders:
    """The language folder with the result folder on top of it.

    A file that is already in the result folder is read from there, so several
    rounds add up without touching the language folder.
    """

    uro: Path
    out: Path

    def find(self, rel):
        """Return the current path of a file, given relative to the language folder."""
        result = self.out / rel
        return result if result.exists() else self.uro / rel

    def read(self, rel):
        r"""Return the text of a file, with \n line endings."""
        return self.find(rel).read_bytes().decode("utf-8").replace("\r\n", "\n")

    def write(self, rel, text):
        """Write a file in the result folder, keeping the line endings the file has now."""
        current = self.find(rel)
        crlf = current.exists() and b"\r\n" in current.read_bytes()
        target = self.out / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))

    def markdown(self, folder):
        """Return the relative paths of the Markdown files in a folder, by name."""
        names = {p.name for root in (self.uro, self.out) for p in (root / folder).glob("*.md")}
        return [f"{folder}/{name}" for name in sorted(names)]


def load(uro=None, out=None, config=CONFIG):
    """Return the Folders for the command-line values `uro` and `out` (None when not given)."""
    settings = {}
    if config.exists():
        try:
            settings = tomllib.loads(config.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            raise ConfigError(f"{config} is not valid TOML: {error}. Write Windows paths in single quotes.") from error
        unknown = set(settings) - {"uro", "out"}
        if unknown:
            raise ConfigError(f"{config} has unknown settings: {', '.join(sorted(unknown))}. Use only `uro` and `out`.")

    def pick(flag, name, default):
        if flag:
            return Path(flag).resolve()
        if settings.get(name):
            return (config.parent / settings[name]).resolve()
        return default

    language = pick(uro, "uro", (APP.parent / "uro").resolve())
    if not (language / "grammar" / "grammar.md").is_file():
        raise ConfigError(
            f"No Uro language folder at {language}.\n"
            f"Clone it next to this repository:\n"
            f"    git clone https://github.com/skin27/uro.git \"{APP.parent / 'uro'}\"\n"
            f"or point to it with --uro, or with `uro = '...'` in {config}.")
    return Folders(language, pick(out, "out", language))
