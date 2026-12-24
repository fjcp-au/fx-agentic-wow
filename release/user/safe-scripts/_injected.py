"""
The credentials MICA injects into a curated script that declares `injected:`: stdin's first line, one compact JSON
object of strings, then the script's own stdin unchanged; no value is ever printed or put in an error message
"""

import json
import sys


def read_injected() -> dict[str, str]:
    """
    Read and parse exactly the first line of stdin, leaving the rest of stdin for the script; read that rest through
    sys.stdin, not sys.stdin.buffer, since the text layer may already hold some of it
    """
    line = sys.stdin.readline()

    try:
        value = json.loads(line)
    except json.JSONDecodeError:
        raise SystemExit("ERROR: stdin's first line is not the injected credentials (run this script through MICA)") from None

    if not isinstance(value, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in value.items()):
        raise SystemExit("ERROR: the injected credentials are not a JSON object of strings")

    return value
