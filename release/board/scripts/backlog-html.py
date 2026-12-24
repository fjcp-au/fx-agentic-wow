#!/usr/bin/env -S uv run --script
"""
Regenerate docs/queues/product-backlog.html: a filterable page of the backlog.
Run from anywhere: uv run scripts/backlog-html.py
"""
import html
from collections import Counter
import re
from pathlib import Path

import backlog

ORDER = ["top", "high", "medium", "low", "none"]
UNIQUE_TAILS: set[str] = set()
MARKS = {"todo": "○", "wip": "◐", "done": "✓", "cancelled": "✕"}
DOCS  = backlog.DOCS


def main() -> None:
    items  = [read_item(p) for p in sorted((DOCS / "product-backlog").glob("2*.md"))]
    out    = DOCS / "queues" / "product-backlog.html"
    tails  = Counter(i["id"][8:14] for i in items if i["status"] in ("todo", "wip"))
    UNIQUE_TAILS.update(t for t, n in tails.items() if n == 1)
    opened = sorted((i for i in items if i["status"] not in ("done", "cancelled")), key=lambda i: (rank(i), i["created"]))
    done   = sorted((i for i in items if i["status"] == "done"), key=lambda i: i["created"], reverse=True)
    gone   = sorted((i for i in items if i["status"] == "cancelled"), key=lambda i: i["created"], reverse=True)
    out.write_text(render(opened, done, gone), encoding="utf-8")
    print(f"wrote {out}: {len(opened)} open, {len(done)} done")


def read_item(path: Path) -> dict:
    text  = path.read_text(encoding="utf-8")
    front = re.match(r"---\n(.*?)\n---\n", text, re.S)
    meta  = dict(l.split(": ", 1) for l in (front.group(1).splitlines() if front else []) if ": " in l)
    head  = re.search(r"^# (.*)$", text, re.M)
    title = head.group(1) if head else path.stem
    tags  = []
    while m := re.match(r"\[([a-z]+)\]\s*", title):
        tags.append(m.group(1))
        title = title[m.end():]
    return {"id": path.stem, "status": meta.get("status", "open"), "prio": meta.get("priority", "none"),
            "created": meta.get("created", "")[:10], "tags": tags, "title": title}


def rank(item: dict) -> int:
    return ORDER.index(item["prio"]) if item["prio"] in ORDER else len(ORDER) - 1


def stamp(item: dict) -> str:
    digits = item["id"][:14]
    return f"{digits[:-6]}<u>{digits[-6:]}</u>" if item["status"] in ("todo", "wip") and digits[-6:] in UNIQUE_TAILS else digits


def row(item: dict) -> str:
    chips = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in item["tags"])
    return (f'<li data-tags="{" ".join(item["tags"])}" data-text="{html.escape(item["title"].lower())} {item["id"]}">'
            f'<span class="id" title="{item["id"]}">{stamp(item)}</span>'
            f'<a class="t" href="product-backlog/{item["id"]}.md">{html.escape(item["title"])}</a>'
            f'<span class="tags">{chips}</span>'
            f'<span class="st s-{item["status"]}" title="{item["status"]}">{MARKS.get(item["status"], "?")} {item["status"]}</span></li>')


def section(name: str, items: list[dict], css: str, opened: bool) -> str:
    return (f'<details {"open" if opened else ""} class="{css}"><summary>{name} <b>{len(items)}</b></summary>'
            f'<ul>{"".join(map(row, items))}</ul></details>')


def render(opened: list[dict], done: list[dict], gone: list[dict]) -> str:
    body = ""
    for prio in ORDER:
        group = [i for i in opened if ORDER[rank(i)] == prio]
        if group:
            body += section(prio, group, f"p-{prio}", True)
    body += section("done", done, "done", False)
    body += section("cancelled", gone, "done cancelled", False)
    return PAGE.replace("@COUNTS@", f"{len(opened)} open, {len(done)} done").replace("@BODY@", body)


PAGE = """<!doctype html><meta charset=utf-8><title>Product backlog</title>
<style>
body{font:15px -apple-system,system-ui,sans-serif;max-width:60em;margin:2em auto;padding:0 1em;background:#fafafa;color:#222}
h1{margin-bottom:.2em} input{width:100%;padding:.5em;font-size:1em;border:1px solid #ccc;border-radius:6px;margin:.5em 0 1em;box-sizing:border-box}
details{margin:.6em 0;border-left:6px solid var(--c);background:#fff;border-radius:6px;box-shadow:0 1px 2px #0002}
summary{padding:.5em .8em;cursor:pointer;font-weight:600;text-transform:capitalize}
.p-top{--c:#d33}.p-high{--c:#e8890c}.p-medium{--c:#d4b400}.p-low{--c:#4a8}.p-none{--c:#999}.done{--c:#bbb}
ul{list-style:none;margin:0;padding:0 .8em .5em} li{display:flex;gap:.4em;align-items:baseline;padding:.25em 0;border-top:1px solid #eee}
.tag{font-size:.75em;background:#e6eefc;color:#245;border-radius:4px;padding:0 .4em;font-family:monospace}
.id{flex:0 0 9.5em;font-size:.8em;font-family:monospace;color:#999}.st{flex:0 0 8em;white-space:nowrap;font-size:.8em;font-family:monospace;color:#888;text-align:left}.s-todo{color:#889}.s-wip{color:#d4800c;font-weight:700}.s-done{color:#3a8a4a}.s-cancelled{color:#aaa}.cancelled .t{text-decoration:line-through} .tags{flex:0 0 11em;display:flex;flex-wrap:wrap;gap:.3em} .t{flex:1;color:inherit;text-decoration:none} .t:hover{text-decoration:underline}
.d{color:#999;font-size:.8em;white-space:nowrap} .done li{color:#888} li.hide{display:none}
</style>
<h1>Product backlog</h1><div>@COUNTS@</div>
<input id=q placeholder="Filter by text or tag (e.g. isos)" autofocus>
@BODY@
<script>
q.oninput=()=>{const v=q.value.toLowerCase();document.querySelectorAll('li').forEach(l=>
l.classList.toggle('hide',v&&!(l.dataset.text.includes(v)||l.dataset.tags.includes(v))))}
</script>"""


if __name__ == "__main__":
    main()
