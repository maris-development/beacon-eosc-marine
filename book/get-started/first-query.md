# Run a first query

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Select columns

This query gets ten rows from the Argo table.

```python
df = client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "PRES", "TEMP", "PSAL"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
print(df)
```

- `sql_query` makes the query. It sends nothing.
- `to_pandas_dataframe` sends the query and returns the result.
- One row is one measurement at one time, one position and one pressure.

## Rules for names

Put each table name and each column name in double quotes.
Put each text value in single quotes.

| Correct | Not correct | Reason |
|---|---|---|
| `"TEMP"` | `TEMP` | SQL changes a name with no quotes to lower case. |
| `"TEMP.units"` | `TEMP.units` | SQL reads the dot as a separator. |
| `'2020-01-01T00:00:00Z'` | `"2020-01-01T00:00:00Z"` | Double quotes make a column name. |

## Filter on time, position and pressure

Always add a filter. A table can hold billions of rows.

This query gets the Argo measurements in the Mediterranean Sea for one week.
It keeps the measurements in the top 10 decibar.

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "JULD", "LATITUDE", "LONGITUDE", "PRES", "TEMP", "PSAL"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
      AND "PRES" BETWEEN 0 AND 10
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
print(df.head())
```

## Count before you download

A count shows the size of a subset before you get it.

```python
df = client.sql_query("""
    SELECT count(*) AS "ROWS", count("TEMP") AS "TEMPERATURE_VALUES"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-02-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
""").to_pandas_dataframe()
print(df)
```

```{important}
The columns in the query set the number of rows.
`JULD`, `LATITUDE` and `LONGITUDE` have one value for each profile.
`PRES` and `TEMP` have one value for each measurement in a profile.
A query with profile columns only returns one row for each profile.
A query with a measurement column returns one row for each measurement.
This query uses `TEMP`, so `count(*)` counts measurements.
```

## Next steps

- [Save the results](save-results.md) as a file.
- [Query a source](../sources/index.md) shows the columns of each table.
- [SQL examples](../reference/sql-examples.md) shows more query patterns.
