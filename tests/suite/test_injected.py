import io
import subprocess
import sys

import pytest

import _injected

from conftest import SCRIPTS_DIR


SECRET = "s3cr3t-value"

# the toolbox's runner: isolated mode, with only the script's own directory appended to sys.path
RUNNER = "import os, runpy, sys\nscript = sys.argv.pop(1)\nsys.path.append(os.path.dirname(os.path.realpath(script)))\nrunpy.run_path(script, run_name='__main__')\n"

PROBE = """\
import json, sys
from _injected import read_injected
creds = read_injected()
print(json.dumps({"names": list(creds), "matches": creds.get("api-key") == "s3cr3t-value", "rest": sys.stdin.read()}))
"""


def feed(monkeypatch: pytest.MonkeyPatch, text: str) -> io.StringIO:
    monkeypatch.setattr(sys, "stdin", stream := io.StringIO(text))
    return stream


def test_reads_the_credentials_in_declaration_order(monkeypatch: pytest.MonkeyPatch) -> None:
    feed(monkeypatch, '{"api-key":"s3cr3t-value","user":"felix"}\n')

    assert list(creds := _injected.read_injected()) == ["api-key", "user"]
    assert creds == {"api-key": SECRET, "user": "felix"}


def test_leaves_the_scripts_own_stdin_unread(monkeypatch: pytest.MonkeyPatch) -> None:
    stream = feed(monkeypatch, '{"api-key":"s3cr3t-value"}\nline one\n{"not": "credentials"}\n')

    assert _injected.read_injected() == {"api-key": SECRET}
    assert stream.read() == 'line one\n{"not": "credentials"}\n'


def test_a_value_with_a_newline_stays_on_one_line(monkeypatch: pytest.MonkeyPatch) -> None:
    stream = feed(monkeypatch, '{"pem":"a\\nb"}\nrest\n')

    assert _injected.read_injected() == {"pem": "a\nb"}
    assert stream.read() == "rest\n"


@pytest.mark.parametrize("line", ["", "\n", "not json s3cr3t-value\n", '{"api-key": "s3cr3t-value"\n'])
def test_refuses_a_missing_or_malformed_line_without_echoing_it(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], line: str,
) -> None:
    feed(monkeypatch, line)

    with pytest.raises(SystemExit, match="not the injected credentials") as e:
        _injected.read_injected()

    assert SECRET not in str(e.value.code)
    assert e.value.__context__ is None or e.value.__suppress_context__
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize("line", ['["s3cr3t-value"]\n', '{"api-key": 5}\n', '"s3cr3t-value"\n', '{"api-key": null}\n'])
def test_refuses_anything_but_an_object_of_strings_without_echoing_it(monkeypatch: pytest.MonkeyPatch, line: str) -> None:
    feed(monkeypatch, line)

    with pytest.raises(SystemExit, match="not a JSON object of strings") as e:
        _injected.read_injected()

    assert SECRET not in str(e.value.code)


def test_a_script_gets_its_credentials_and_its_own_stdin_through_a_real_pipe(tmp_path_factory: pytest.TempPathFactory) -> None:
    """
    Run a probe script beside a copy of the helper the way the toolbox does, so the pipe's buffering is real
    """
    scripts = tmp_path_factory.mktemp("scripts")
    (scripts / "_injected.py").write_text((SCRIPTS_DIR / "_injected.py").read_text(encoding="utf-8"), encoding="utf-8")
    (scripts / "probe.py").write_text(PROBE, encoding="utf-8")
    own_stdin = "x" * 100_000 + "\nlast line\n"

    result = subprocess.run(
        [sys.executable, "-I", "-c", RUNNER, str(scripts / "probe.py")],
        input          = '{"api-key":"s3cr3t-value"}\n' + own_stdin,
        capture_output = True,
        text           = True,
        check          = True,
    )

    assert result.stdout.strip() == '{"names": ["api-key"], "matches": true, "rest": "' + own_stdin.replace("\n", "\\n") + '"}'
    assert SECRET not in result.stdout + result.stderr
