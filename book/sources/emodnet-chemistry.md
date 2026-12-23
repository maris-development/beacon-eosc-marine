# EMODnet Chemistry

The table `emodnet_chemistry` holds the eutrophication collection of EMODnet Chemistry.
The column names come from ODV files. Many names have spaces.

## Main columns

| Column | Content |
|---|---|
| `Cruise`, `Station` | The cruise and the station. |
| `LOCAL_CDI_ID`, `EDMO_code` | The identifier of the dataset and of the data centre. |
| `yyyy-mm-ddThh:mm:ss.sss` | The time of the station. |
| `time_ISO8601` | The time of the measurement, for a time series. |
| `Latitude`, `Longitude` | The position. |
| `Depth` | Depth in metres. |
| `Water body chlorophyll-a` | Chlorophyll-a. |
| `Water body dissolved oxygen concentration` | Dissolved oxygen. |
| `Water body nitrate`, `Water body phosphate`, `Water body silicate` | Nutrients. |
| `ITS-90 water temperature`, `Water body salinity` | Temperature and salinity. |
| `Water body nitrate_qc` | The quality flag of each value, as text. The flag `'1'` means good. |

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Get nutrients in a region

This query gets the nutrient values in the North Sea for one month.

```python
df = client.sql_query("""
    SELECT "Cruise", "Station", "yyyy-mm-ddThh:mm:ss.sss", "Latitude", "Longitude", "Depth",
           "Water body nitrate", "Water body nitrate_qc",
           "Water body phosphate", "Water body phosphate_qc"
    FROM "emodnet_chemistry"
    WHERE "yyyy-mm-ddThh:mm:ss.sss" >= '2015-06-01T00:00:00Z'
      AND "yyyy-mm-ddThh:mm:ss.sss" < '2015-07-01T00:00:00Z'
      AND "Longitude" BETWEEN -4.0 AND 9.0
      AND "Latitude" BETWEEN 51.0 AND 61.0
      AND "Water body nitrate" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Use short output names

`AS` gives an output column a new name.
This query keeps the values with the flag `'1'`.

```python
df = client.sql_query("""
    SELECT "yyyy-mm-ddThh:mm:ss.sss" AS "TIME",
           "Latitude" AS "LATITUDE",
           "Longitude" AS "LONGITUDE",
           "Depth" AS "DEPTH",
           "Water body chlorophyll-a" AS "CHLOROPHYLL"
    FROM "emodnet_chemistry"
    WHERE "yyyy-mm-ddThh:mm:ss.sss" >= '2015-06-01T00:00:00Z'
      AND "yyyy-mm-ddThh:mm:ss.sss" < '2015-07-01T00:00:00Z'
      AND "Longitude" BETWEEN -4.0 AND 9.0
      AND "Latitude" BETWEEN 51.0 AND 61.0
      AND "Water body chlorophyll-a_qc" = '1'
""").to_pandas_dataframe()
print(len(df), "rows")
```

`WHERE` cannot use an output name. Use the source column name in `WHERE`.

The [EMODnet Chemistry harmonization notebook](../harmonization/eutrophication/emodnet-chemistry.ipynb) shows the full mapping.
