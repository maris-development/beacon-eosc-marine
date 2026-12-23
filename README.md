# Beacon for EOSC-Marine

This repository holds a Jupyter Book that shows how to use [Beacon](https://docs.beacon-datalake.org/) in EOSC-Marine.
It also holds the notebooks that we use to make the merged products.

This repository replaces [beacon-blue-cloud](https://github.com/maris-development/beacon-blue-cloud).

The book targets Beacon 2.1.0.
The EOSC-Marine Beacon instance is `https://beacon-eosc-marine.d4science.org/`.
Each harmonization query ran on this instance on 2026-12-23, for one year and with a row limit.
A full run for all years is not done yet.
The page `book/harmonization/index.md` lists the known problems on the instance.

## Content

| Folder | Content |
|---|---|
| `book/` | The pages and notebooks of the book. |
| `book/harmonization/` | The harmonization notebooks, one for each data source. |
| `tools/` | Scripts for maintenance. |
| `tests/` | Checks that run with no Beacon instance. |

## Build the book

The build needs Python 3.10 or later and Node.js.

```bash
pip install -r requirements-dev.txt
jupyter book build --html
```

The result is in `_build/html`.

## Run the checks

```bash
pytest
```

The checks parse the SQL of each harmonization notebook.
They also compare the output columns with the Blue-Cloud notebook of the same source.

## Run the page examples on the instance

This script runs the Python examples of each page on the EOSC-Marine Beacon instance.
Set the environment variable `BEACON_TOKEN` first.

```bash
python tools/run_book_examples.py
```

Each example has a time filter or a row limit, so each result is small.

## Release

Git tags hold the versions. There are no version folders.
The current version of the book is 0.1.
The version of the book is independent of the Beacon version.

1. Make a tag `v<book version>`, for example `v0.1`.
2. Make a GitHub release from the tag.

A push to `main` publishes the book to GitHub Pages.
