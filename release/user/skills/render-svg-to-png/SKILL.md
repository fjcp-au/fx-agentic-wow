---
name: render-svg-to-png
description: "Use to render an SVG to PNG so you can see it, since read-binary cannot attach an SVG."
---


# 'Render SVG to PNG' skill

**Use when** the user says 'render this SVG', 'convert SVG to PNG', 'show me the SVG' or 'rasterize', or when you need to visually inspect an .svg file (e.g. a generated diagram) since read-binary cannot attach SVGs. Rasterizes an SVG file to PNG so it can be viewed inline.


## CRITICAL: use `image-tools convert` and nothing else

It is installed locally and works inside the sandbox via `run-shell` (no network).

Do **not** use any other renderer, or any other `image-tools` subcommand, under any circumstances.

If `image-tools` appears unavailable, stop and say so rather than substituting something else.


## Command

```bash
image-tools convert --input <INPUT>.svg --output <OUTPUT>.png <SIZE-FLAG>
```

Pass **exactly one** size flag:

| Flag       | Meaning                                                      |
| ---------- | ------------------------------------------------------------ |
| `--scale`  | Multiply the SVG's intrinsic size — default choice, e.g. `2` |
| `--width`  | Output width: `200`, `200px`, `200mm`, `20cm`                |
| `--height` | Output height, same units as `--width`                       |

`--width` and `--height` preserve aspect ratio, and accept `--dpi` to control `mm`/`cm` conversion.


## Where the PNG goes

This depends on **who asked for the render**:

| Who                                                 | Output path                                                                             |
| --------------------------------------------------- | --------------------------------------------------------------------------------------- |
| **The user asked** for the render                   | Beside the input: same directory, same basename, `.png` extension. It is a deliverable. |
| **You** decided to render, to inspect your own work | `$(tmp)/`, the conversation's own scratch folder. It is a throwaway preview — say so.   |

Never write to `/tmp` (not writable in the sandbox). `$(tmp)/` is cleared after a week unused, and a shell doesn't expand it: there, use `$MICA_AGENT_TMP`, which names the same folder (it was `$MICA_CONVERSATION_TMP`, which still works for 30 days after fx-microharness's agents release). Anything worth keeping belongs in a scripts folder, not `tmp/`.

```bash
# User asked: "render _wiki/_inbox/diagram.svg"
image-tools convert --input _wiki/_inbox/diagram.svg --output _wiki/_inbox/diagram.png --scale 2

# Your own preview check
image-tools convert --input _wiki/_inbox/diagram.svg --output "$MICA_AGENT_TMP/diagram.png" --scale 2

# Wide diagram with small text
image-tools convert --input diagram.svg --output diagram.png --width 2400

# Print resolution
image-tools convert --input diagram.svg --output diagram.png --width 20cm --dpi 300
```


## Notes

- Render, then look at the PNG with `read-binary`, which attaches it so you see the real image. The `.svg` is always the source of truth.
- Paths resolve from `run-shell`'s cwd (the `cwd:` row says where: your home directory unless you have `cd`'d elsewhere): give them relative to it, or absolute.
- If text looks soft, raise `--scale` or pin a larger `--width`.
- Ignore harmless stderr noise like `OMP: Warning #179`; check the exit code and output file instead.
