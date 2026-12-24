"""
Run another program from a curated script, as an argv (never a shell), and give back its exit code and output
"""

import json
import os
import re
import subprocess
import sys

from argparse import ArgumentTypeError


# an id or an address starts with a letter or digit, so it can never be read as a flag
WORD = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]*")


def run_argv(argv: list[str], stdin: str | None = None) -> int:
    """
    Run argv with stdin as its input (none: EOF), print its stdout and stderr as they are, and return its exit code;
    a program that is not installed is an error message and 127
    """
    try:
        done = subprocess.run(argv, input=stdin or "", text=True, capture_output=True, check=False)
    except FileNotFoundError:
        print(f"ERROR: {argv[0]} is not installed", file=sys.stderr)
        return 127

    sys.stdout.write(done.stdout)
    sys.stderr.write(done.stderr)
    return done.returncode


def microbox_args() -> list[str]:
    """
    fx-macromail's --microbox for this microspace, since MICA's working directory is not always its root
    """
    root = os.environ.get("MICA_MICROSPACE_ROOT")
    return ["--microbox", root] if root else []


def word_arg(raw: str) -> str:
    """
    An argparse type for an id or an address, which must not be able to pass for a flag
    """
    if not WORD.fullmatch(raw):
        raise ArgumentTypeError(f"not a plain id or address: {raw!r}")

    return raw


def words_arg(raw: str) -> list[str]:
    """
    An argparse type for a list of ids or addresses, which MICA passes as JSON text; a bare string is one
    """
    if not raw.startswith("["):
        return [word_arg(raw)]

    try:
        value = json.loads(raw)
    except json.JSONDecodeError as e:
        raise ArgumentTypeError(f"not a valid JSON list ({e})") from None

    if not value:
        raise ArgumentTypeError("expected a non-empty list")

    return [word_arg(w if isinstance(w, str) else "") for w in value]
