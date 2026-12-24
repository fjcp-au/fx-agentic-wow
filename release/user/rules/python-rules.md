---
paths: ['**/*.py']
---


# Python rules


## Python version and features

- Python 3.14+
- Match statements in preference to if/elif/else chains where appropriate
- Walrus operator (`:=`) used where it improves readability
- Dataclasses for all structured data
- `pathlib.Path` in preference to `os.path` wherever file system paths are involved, including in the CLI
- `Path.read_text()` and `Path.write_text()` in preference to `with open(...) as f:`
- Always specify encoding as UTF-8 when reading and writing from text files


## General technical approaches

- Prefer object-oriented over procedural
- Prefer functional where possible (generator expressions, comprehensions)
- Prefer declarative over imperative
- Use fluent interfaces and the builder pattern where appropriate
- Favour pseudo-constructor class methods named `from_<source>` (`from_path`, `from_file`, `from_json`), returning `Self`, over free functions or an overloaded `__init__`; pair each with a `to_<target>` method (`to_path`, `to_file`, `to_json`) for the reverse


## Testing

- Always generate automated unit tests for all code, with 100% coverage
- Use `pytest` as the testing framework
- Always run tests after changes; ensure all pass before finishing


## Commenting code

- Code should be self-documenting through clear naming and structure
- Redundant comments and docstrings are omitted
- Module docstrings are a brief description only (2-3 lines max)
- Comments only where the *why* is non-obvious; never explain *what*, the code should speak for itself
- Docstrings always use triple-quoted strings with opening and closing `"""` on their own lines (even for one-liners)


## Ordering of code in files

Functions ordered from highest to lowest abstraction (e.g. `main()` first)


## Imports

- Group imports: stdlib → third-party → local, with a blank line between groups
- Align import statements within each group


## Type hints

- Extensive type hints on all functions and methods, and strict type checking
- Modern lowercase generics: `list`, `dict`, `set` (not `List`, `Dict`, `Set`)
- Use `Self` for methods returning the same type (not `'ClassName'`)
- Minimise the use of `cast`


## Semantic type aliases

For domain concepts — use these instead of bare `float`, `str`, `int`:
- Common types (`Index`, `Count`, `Number`, `RowIndex`, `Pixels`)
- Domain types (`PersonID`, `PersonName`, `SquadName`, etc.)

```python
type Pixels     = float
type PersonID   = str
type PersonName = str
type SquadName  = str
```


## String literals

- Prefer `"` for all strings unless they contain double quotes
- Prefer `'` for strings that contain double quotes, to avoid backslashes


## Naming

- Uppercase acronyms in class names: `OCRResult`, not `OcrResult`
- Natural English plurals: `people`, not `persons`


## Formatting code


### Vertical alignment

Align assignments, parameters, and dataclass fields into columns for visual scannability:

```python
from pathlib   import Path
from xml.etree import ElementTree as ET

x:     Pixels
y:     Pixels
width: Pixels
```


### Double blank lines

Between top-level function and class definitions


### Single-line match arms

Where the body is short

```python
match by:
    case 'x': return sorted(regions, key=lambda r: r.x)
    case 'y': return sorted(regions, key=lambda r: r.y)
```


### Ellipsis body

For empty exception classes:

```python
class AspectRatioMismatchError(Exception): ...
```


## Executable scripts and MICA's curated scripts

- For directly executable scripts, use the hashbang `#!/usr/bin/env -S uv run --script`
- MICA's curated scripts (`safe-scripts/`, `unsafe-scripts/`, `reported-scripts/`) run under the harness's own `python3 -I`, never uv, so they must use the standard library only; their tests still run with `uv run pytest`
