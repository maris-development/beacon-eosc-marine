# SQL examples

Each example uses the `beacon-api` package.
One Beacon instance holds one table for each source. Most examples use the table `argo`.
Each example has a time filter or a row limit, so each result is small.

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
client.check_status()
```

## List the tables

```python
tables = client.list_tables()
print(list(tables))
```

## Look at the schema

```python
schema = tables["argo"].get_table_schema_arrow()
for field in schema:
    print(field.name, field.type)
```

## Select columns

Beacon runs the query when you call a `to_*` method.

```python
df = client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
```

Put each column name in double quotes.
A name with a space, a dot or an upper-case letter does not work without quotes.

## Filter on a time range

Write a time as text in the ISO 8601 format.

```python
df = client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
""").to_pandas_dataframe()
```

## Filter on a bounding box

This example selects the Mediterranean Sea.

```python
df = client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
""").to_pandas_dataframe()
```

## Filter on a polygon

`ST_Point` makes a point from the longitude and the latitude of a row.
`ST_GeomFromText` makes a polygon from text in the WKT format.
`ST_Within` keeps the rows with a point in the polygon.

This example selects the Adriatic Sea.
Write each corner as longitude, a space, and latitude.
The last corner must be the same as the first corner.

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "JULD", "LATITUDE", "LONGITUDE", "PRES", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-02-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN 12.0 AND 20.0
      AND "LATITUDE" BETWEEN 39.5 AND 46.0
      AND ST_Within(
          ST_Point("LONGITUDE", "LATITUDE"),
          ST_GeomFromText('POLYGON ((12.0 45.8, 13.8 45.8, 19.6 41.9, 19.6 40.0, 18.4 39.8, 15.0 41.5, 12.2 44.0, 12.0 45.8))')
      )
""").to_pandas_dataframe()
```

The bounding box around the polygon is not necessary, but it can make the query faster.
The [spatial functions](https://docs.beacon-datalake.org/docs/2.1.0/sql/spatial-functions) page lists each geometry function.

## Filter on a pressure range and on missing values

```python
df = client.sql_query("""
    SELECT "JULD", "PRES", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "PRES" BETWEEN 0 AND 50
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
```

## Select an attribute

Each attribute of a NetCDF variable is a column.
The column name is the variable name, a dot, and the attribute name.
A global attribute starts with a dot.

```python
df = client.sql_query("""
    SELECT "TEMP", "TEMP.units", "TEMP.standard_name", ".featureType"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
```

## Use the first value that is not null

`coalesce` returns its first argument that is not null.
This example prefers the adjusted value.

```python
df = client.sql_query("""
    SELECT coalesce("TEMP_ADJUSTED", "TEMP") AS "TEMPERATURE"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
```

## Rename a column

```python
df = client.sql_query("""
    SELECT "JULD" AS "COMMON_TIME", "PSAL" AS "COMMON_SALINITY"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
```

## Use a mapping function

`map_wod_quality_flag` converts a World Ocean Database flag to a SeaDataNet flag.

```python
df = client.sql_query("""
    SELECT
        "Temperature",
        map_wod_quality_flag("Temperature_WODflag") AS "TEMPERATURE_QC"
    FROM "wod"
    LIMIT 10
""").to_pandas_dataframe()
```

The [function reference](https://docs.beacon-datalake.org/docs/2.1.0/sql/function-reference) lists each function.

`pressure_to_depth_teos_10` converts pressure in decibar to depth in metres.

```python
df = client.sql_query("""
    SELECT "PRES", pressure_to_depth_teos_10("PRES", "LATITUDE") AS "DEPTH"
    FROM "argo"
    LIMIT 10
""").to_pandas_dataframe()
```

## Write a Parquet file

```python
client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
""").to_parquet("subset.parquet")
```

## Write a NetCDF file

```python
client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
""").to_netcdf("subset.nc")
```

## Write a CSV file

```python
client.sql_query("""
    SELECT "JULD", "LATITUDE", "LONGITUDE", "TEMP"
    FROM "argo"
    LIMIT 1000
""").to_csv("subset.csv")
```
