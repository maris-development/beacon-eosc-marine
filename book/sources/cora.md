# CORA

CORA is the in-situ temperature and salinity collection of the Copernicus Marine Service (CMEMS).
The instance has two CORA tables.

| Table | Content |
|---|---|
| `cora_pr` | Profiles: many depths at one time and one position. |
| `cora_ts` | Time series: many times at one position. |

The two tables have almost the same columns.

## Main columns

| Column | Content |
|---|---|
| `PLATFORM_NUMBER` | The code of the platform. |
| `TIME` | The time of the measurement. |
| `LATITUDE`, `LONGITUDE` | The position. |
| `PRES` | Pressure in decibar. |
| `DEPH` | Depth in metres. |
| `TEMP`, `PSAL` | Temperature and salinity. |
| `TEMP_QC`, `PSAL_QC` | The quality flag of each value, as a number. The flag `1` means good. |
| `TEMP_ADJUSTED`, `PSAL_ADJUSTED` | The values after correction. |
| `.source_file` | The source file of the row. |

A row has a pressure, a depth, or the two values.
`cora_pr` also has `PRES_ADJUSTED`. `cora_ts` does not have this column.

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Get profiles in a region

This query gets the profiles in the North Sea for one month.

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "TIME", "LATITUDE", "LONGITUDE",
           "PRES", "DEPH", "TEMP", "TEMP_QC", "PSAL", "PSAL_QC"
    FROM "cora_pr"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Use one depth column

This query converts pressure to depth and uses `DEPH` if there is no pressure.

```python
df = client.sql_query("""
    SELECT "TIME", "LATITUDE", "LONGITUDE",
           coalesce(pressure_to_depth_teos_10("PRES", "LATITUDE"), "DEPH") AS "DEPTH",
           "TEMP", "PSAL"
    FROM "cora_pr"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
      AND "TEMP_QC" = 1
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Get a time series

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "TIME", "LATITUDE", "LONGITUDE", "DEPH", "PRES", "TEMP", "PSAL"
    FROM "cora_ts"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-06-02T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

The harmonization notebooks for [CORA profiles](../harmonization/physics/cora-pr.ipynb) and [CORA time series](../harmonization/physics/cora-ts.ipynb) show the full mapping.
