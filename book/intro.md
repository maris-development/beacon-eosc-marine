# Beacon for EOSC-Marine

Beacon is a query engine for large collections of marine data.
You send one SQL query and you get one subset, in the file format that you select.

This book shows how to use Beacon in EOSC-Marine.

This book targets Beacon 2.1.0.

The EOSC-Marine Beacon instance is `https://beacon-eosc-marine.d4science.org/`.

```{note}
Each harmonization query ran on this instance on 2026-12-23, for one year and with a row limit.
A full run for all years is not done yet.
```

## What this book has

| Part | Content |
|---|---|
| Get started | Install the Python package, connect, and run a first query. |
| Query a source | One notebook for each data source. |
| Use merged data | Query the merged physics and eutrophication products. |
| How we merge | The notebooks that MARIS uses to make the merged products. |
| Reference | SQL examples and links to the Beacon documentation. |

## What you need

- Python 3.10 or later.
- The `beacon-api` package, version 1.3.4 or later.

```bash
pip install "beacon-api>=1.3.4"
```
