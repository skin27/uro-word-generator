"""Command line: python -m uro_words <command>."""

import argparse
import sys
from pathlib import Path

from . import apply, config, coverage, kit, lint, proposals, review


def parser():
    folders = argparse.ArgumentParser(add_help=False)
    folders.add_argument("--uro", metavar="FOLDER", help="language folder to read (default: ../uro)")
    folders.add_argument("--out", metavar="FOLDER", help="result folder to write (default: the language folder)")

    main = argparse.ArgumentParser(prog="python -m uro_words", description="Uro Word Generator")
    commands = main.add_subparsers(dest="command", required=True, metavar="command")

    def add(name, text):
        return commands.add_parser(name, parents=[folders], help=text, description=text)

    def add_for_round(name, text):
        command = add(name, text)
        command.add_argument("round", help="name of the round, such as 0.6")
        return command

    for name, text in (("check", "Check the proposed words of a round against the rules."),
                       ("apply", "Add the reviewed words of a round to the vocabulary tables.")):
        command = add_for_round(name, text)
        command.add_argument("--allow", action="append", default=[], metavar="FORM",
                             help="accept this Uro form although it breaks a rule (can be repeated)")
    command = add_for_round("review", "Open the page where you choose the words of a round.")
    command.add_argument("--port", type=int, default=8765, help="default: 8765")
    command.add_argument("--no-browser", action="store_true", help="only print the address")

    command = add("coverage", "Measure how much of an English word list Uro covers.")
    command.add_argument("word_list", nargs="?", type=Path, default=coverage.DEFAULT_LIST,
                         help="one word per line (default: wordlists/top1000.txt)")
    command.add_argument("--missing", action="store_true", help="also list the words that are missing")
    add("lint", "Check the Uro words against the spelling rules.")
    command = add("kit", "Rebuild learn/words.md, then check the starter kit and the sample texts.")
    command.add_argument("--check", action="store_true", help="only check, write nothing")
    return main


def run(args):
    """Run the command and return whether it succeeded."""
    folders = config.load(args.uro, args.out)
    if args.command == "check":
        return proposals.run(folders, args.round, args.allow)
    if args.command == "review":
        return review.run(folders, args.round, args.port, not args.no_browser)
    if args.command == "apply":
        return apply.run(folders, args.round, args.allow)
    if args.command == "coverage":
        return coverage.run(folders, args.word_list, args.missing)
    if args.command == "lint":
        return lint.run(folders)
    return kit.run(folders, args.check)


def main(argv=None):
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        return 0 if run(parser().parse_args(argv)) else 1
    except (config.ConfigError, proposals.RoundError) as error:
        print(error, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
