# World Ocean Database

The table `wod` holds the World Ocean Database of NOAA.
It has physical and chemical measurements from many instrument types.

## Main columns

| Column | Content |
|---|---|
| `wod_unique_cast` | The number of the cast. |
| `dataset` | The instrument group, for example `CTD` or `profiling float`. |
| `time` | The time of the cast. |
| `lat`, `lon` | The position of the cast. |
| `z` | Depth in metres. |
| `Temperature`, `Salinity` | The physical values. |
| `Oxygen`, `Chlorophyll`, `Nitrate`, `Phosphate`, `Silicate` | The chemical values. |
| `Temperature_WODflag` | The quality flag of each value. The flag `0` means accepted. |
| `Temperature.units` | The unit of each variable. |

The column names are case-sensitive. `time`, `lat`, `lon` and `z` are in lower case.

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Get casts in a region

This query gets the casts in the North Sea for one month.

```python
df = client.sql_query("""
    SELECT "wod_unique_cast", "dataset", "time", "lat", "lon", "z",
           "Temperature", "Temperature_WODflag", "Salinity", "Salinity_WODflag"
    FROM "wod"
    WHERE "time" >= '2015-06-01T00:00:00Z'
      AND "time" < '2015-07-01T00:00:00Z'
      AND "lon" BETWEEN -4.0 AND 9.0
      AND "lat" BETWEEN 51.0 AND 61.0
      AND "Temperature" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
print(df["dataset"].value_counts())
```

## Keep the accepted values

```python
df = client.sql_query("""
    SELECT "wod_unique_cast", "time", "lat", "lon", "z", "Temperature", "Salinity"
    FROM "wod"
    WHERE "time" >= '2015-06-01T00:00:00Z'
      AND "time" < '2015-07-01T00:00:00Z'
      AND "lon" BETWEEN -4.0 AND 9.0
      AND "lat" BETWEEN 51.0 AND 61.0
      AND "Temperature_WODflag" = 0
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Convert the flag to a SeaDataNet flag

`map_wod_quality_flag` converts a WOD flag to a SeaDataNet flag.

```python
df = client.sql_query("""
    SELECT "Temperature_WODflag",
           map_wod_quality_flag("Temperature_WODflag") AS "SEADATANET_FLAG",
           count("Temperature") AS "VALUES"
    FROM "wod"
    WHERE "time" >= '2015-06-01T00:00:00Z'
      AND "time" < '2015-07-01T00:00:00Z'
      AND "lon" BETWEEN -4.0 AND 9.0
      AND "lat" BETWEEN 51.0 AND 61.0
    GROUP BY 1, 2
""").to_pandas_dataframe()
print(df)
```

## Get chemical values

```python
df = client.sql_query("""
    SELECT "wod_unique_cast", "time", "lat", "lon", "z", "Oxygen", "Nitrate", "Phosphate"
    FROM "wod"
    WHERE "time" >= '2015-06-01T00:00:00Z'
      AND "time" < '2015-07-01T00:00:00Z'
      AND "lon" BETWEEN -4.0 AND 9.0
      AND "lat" BETWEEN 51.0 AND 61.0
      AND "Oxygen" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

The harmonization notebooks for [physics](../harmonization/physics/wod.ipynb) and [eutrophication](../harmonization/eutrophication/wod.ipynb) show the full mapping.
