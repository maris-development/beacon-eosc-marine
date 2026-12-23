# Use merged data

MARIS makes two merged products from the source tables.

| Product | Sources | Parameters |
|---|---|---|
| Physics | Argo, CORA, SeaDataNet, World Ocean Database | Temperature and salinity |
| Eutrophication | CMEMS BGC, EMODnet Chemistry, World Ocean Database | Chlorophyll, oxygen and nutrients |

```{warning}
On 2026-12-23, the EOSC-Marine Beacon instance had no table for a merged product.
This page describes the columns of the products. It has no query that ran on the instance.
```

## Why use a merged product

Each source table has its own column names, units and quality flags.
A merged product has one set of columns for all sources.
One query gets the data of all sources.

## The common columns

A common column has the prefix `COMMON_`.

| Column | Content |
|---|---|
| `COMMON_TIME` | The time of the measurement. |
| `COMMON_LATITUDE`, `COMMON_LONGITUDE` | The position. |
| `COMMON_DEPTH` | Depth in metres. |
| `COMMON_TEMPERATURE`, `COMMON_SALINITY` | The value of a parameter. |
| `COMMON_TEMPERATURE_QC` | The quality flag of the value, as a SeaDataNet flag. |
| `COMMON_TEMPERATURE_UNITS` | The unit of the value. |
| `COMMON_TEMPERATURE_P01` | The parameter code in the P01 vocabulary. |
| `COMMON_PLATFORM_L06` | The platform class in the L06 vocabulary. |
| `COMMON_EDMO_CODE` | The EDMO code of the data centre. |
| `COMMON_FEATURE_TYPE` | The type of the dataset, for example `profile`. |

The eutrophication product has the same pattern for each parameter, for example `COMMON_CHLOROPHYLL_PER_VOLUME`.

A merged product also keeps the source columns.
You can compare a common value with its source value.

## Get the common columns from a source table now

You can use the SQL of a harmonization notebook on a source table.
Each notebook in [How we merge](../harmonization/index.md) has one query that makes the common columns for one source.

1. Open the notebook of the source.
2. Copy the SQL from the query cell.
3. Keep the columns that you need.
4. Add your time filter and your position filter.

This example makes four common columns from the Argo table.

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)

df = client.sql_query("""
    SELECT "JULD" AS "COMMON_TIME",
           "LATITUDE" AS "COMMON_LATITUDE",
           "LONGITUDE" AS "COMMON_LONGITUDE",
           pressure_to_depth_teos_10(coalesce("PRES_ADJUSTED", "PRES"), "LATITUDE") AS "COMMON_DEPTH",
           coalesce("TEMP_ADJUSTED", "TEMP") AS "COMMON_TEMPERATURE",
           coalesce("TEMP_ADJUSTED_QC", "TEMP_QC") AS "COMMON_TEMPERATURE_QC"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-08T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
      AND "TEMP" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```
