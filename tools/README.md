# Tools for the VOL Bootloader Project

This directory contains various tools and utilities used in the development and testing of the VOL bootloader project.

## Getting Started

Install the `tool` to run the various utilities from the loader. Alternatively each script should run independently.

1. install `tools/app/` to make the application scripts available.
2. run `$ tool -h` to see the available options and commands.

### Install the App

From the repository root, install the application in editable mode. The `tool`
command imports sibling modules from the checkout, so a regular install does
not include everything it needs:

```sh
$ python -m pip install -e tools/app

# run it.
$ tool -h
```

## General Usage

Generally you'll run:

```sh
# compile run
$ tool cr

# run
$ tool run
```

```
 tool -h
usage: tool [-h] COMMAND ...

Build, clean, and run the Limine kernel template.

positional arguments:
  COMMAND
    cleanup (l)         clean generated build assets
    compile (c)         build a fresh distribution ISO
    first_time (first-time, f)
                        prepare, build, and run (Windows requires MSYS2/Nim setup)
    run (r)             run the compiled ISO
    lcr                 cleanup, compile, then run
    cr                  compile, then run

options:
  -h, --help            show this help message and exit
```

## Static Site Export

Run the Flask documentation site locally:

```sh
tool site run
```

By default the site runs at <http://127.0.0.1:9050/>. Use `--host`, `--port`,
or `--no-debug` to override the defaults.

`tool site export` renders the hosted Flask documentation site as static files
for GitHub Pages. By default it reads `doc_site/config.json`.

```sh
tool site export
```

Export and publish the generated files to the `gh-pages` branch:

```sh
tool site deploy
```

Use `--dry-run` to verify the export and deployment commit without pushing.

The `doc_site/config.json` config controls the source `base_url`, output directory, crawl limit,
stylesheet path, manifest filename, and ignored file patterns such as `.git`
folders.
The default `base_url` is the local `tool site run` server.

The compatibility command still works from the repository root:

```sh
python convert.py
```

## Nim Documentation Metadata

`nim_docs.py` extracts the project's existing `#[ ... ]#` and `##` comments,
associates them with module-level Nim declarations, and recognizes a multiline
comment beginning on line one as file documentation. It is intended as a source
of metadata for a custom documentation site rather than as a replacement for
Nim's compiler or documentation generator.

Print a summary:

```sh
python tools/nim_docs.py kernel/src/core/display/gradient.nim
```

Emit JSON for one module:

```sh
python tools/nim_docs.py \
  kernel/src/core/display/gradient.nim \
  --json --pretty > gradient.json
```

The parser is also importable by a Flask application:

```python
from tools.nim_docs import parse_nim_source

module = parse_nim_source("kernel/src/core/display/gradient.nim")
page = module.to_dict()
```

The resulting module contains its path, module name, imports, includes,
declarations, visibility, source lines, signatures, and extracted documentation.
Each import/include entry contains its `name`, optional `alias`, source `line`,
and `.nim` `filename`. Indented locals and object fields are ignored so each
result represents a module-level page entry.


