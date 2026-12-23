# Argo

The table `argo` holds the profiles of the Argo floats.
A float measures pressure, temperature and salinity while it moves up through the water.

## Main columns

| Column | Content |
|---|---|
| `PLATFORM_NUMBER` | The WMO number of the float. |
| `CYCLE_NUMBER` | The number of the profile of the float. |
| `JULD` | The time of the profile. |
| `LATITUDE`, `LONGITUDE` | The position of the profile. |
| `PRES`, `TEMP`, `PSAL` | Pressure, temperature and salinity, as the float sent them. |
| `PRES_ADJUSTED`, `TEMP_ADJUSTED`, `PSAL_ADJUSTED` | The values after correction. |
| `PRES_QC`, `TEMP_QC`, `PSAL_QC` | The quality flag of each value, as text. The flag `'1'` means good. |
| `DATA_MODE` | `R` for real time, `A` for adjusted, `D` for delayed mode. |
| `TEMP.units`, `PSAL.units` | The unit of each variable. |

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

This query gets the profiles in the Mediterranean Sea for one week.

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "CYCLE_NUMBER", "JULD", "LATITUDE", "LONGITUDE",
           "PRES", "TEMP", "TEMP_QC", "PSAL", "PSAL_QC"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Prefer the adjusted values

`coalesce` returns its first argument that is not null.
This query uses the adjusted value, and the initial value if there is no adjusted value.
It keeps the values with the flag `'1'`.

```python
df = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "JULD", "LATITUDE", "LONGITUDE",
           coalesce("PRES_ADJUSTED", "PRES") AS "PRESSURE",
           coalesce("TEMP_ADJUSTED", "TEMP") AS "TEMPERATURE",
           coalesce("PSAL_ADJUSTED", "PSAL") AS "SALINITY"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
      AND coalesce("TEMP_ADJUSTED_QC", "TEMP_QC") = '1'
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Get all profiles of one float

```python
df = client.sql_query("""
    SELECT "CYCLE_NUMBER", "JULD", "LATITUDE", "LONGITUDE", "PRES", "TEMP", "PSAL"
    FROM "argo"
    WHERE btrim("PLATFORM_NUMBER") = '6902845'
      AND "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-02-01T00:00:00Z'
""").to_pandas_dataframe()
print(df["CYCLE_NUMBER"].nunique(), "profiles")
```

`PLATFORM_NUMBER` can have spaces at the end. `btrim` removes them.

## Convert pressure to depth

`pressure_to_depth_teos_10` converts pressure in decibar to depth in metres.

```python
df = client.sql_query("""
    SELECT "PRES", pressure_to_depth_teos_10("PRES", "LATITUDE") AS "DEPTH", "TEMP"
    FROM "argo"
    WHERE btrim("PLATFORM_NUMBER") = '6902845'
      AND "JULD" >= '2020-01-05T00:00:00Z'
      AND "JULD" < '2020-01-06T00:00:00Z'
""").to_pandas_dataframe()
print(df.head())
```

The [Argo harmonization notebook](../harmonization/physics/argo.ipynb) shows the full mapping to the common columns.
