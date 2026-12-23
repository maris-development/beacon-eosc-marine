# Get started

This part shows how to get your first subset from the EOSC-Marine Beacon instance.

| Step | Page | Result |
|---|---|---|
| 1 | [Install](install.md) | The `beacon-api` package is on your computer. |
| 2 | [Connect](connect.md) | You see the tables and the columns of the instance. |
| 3 | [Run a first query](first-query.md) | You have a subset as a pandas DataFrame. |
| 4 | [Save the results](save-results.md) | You have the subset as a file. |

## How Beacon works

- One Beacon instance holds the data of all sources.
- Each source is one table, for example `argo`.
- Each variable of the source files is one column, for example `TEMP`.
- You send one SQL query. Beacon returns one result.

The instance address is `https://beacon-eosc-marine.d4science.org/`.
