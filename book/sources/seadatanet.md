# SeaDataNet

The table `seadatanet` holds the temperature and salinity collection of the SeaDataNet CDI service.
Many data centres supply the files, and each centre selects its own variable names.

## Many columns

The table has more than 150 000 columns.
Most variable names are codes of the [P01 vocabulary](https://vocab.nerc.ac.uk/collection/P01/current/).
One parameter can be in many columns.

| Parameter | Examples of columns |
|---|---|
| Temperature | `TEMPPR01`, `TEMPST01`, `TEMPCC01`, `PSSTTS01` |
| Salinity | `PSALPR01`, `PSLTZZ01`, `PSALST01`, `ASLTZZ01` |
| Pressure | `PRES`, `PRESPR01`, `PRESPS02` |
| Depth | `DEPTH`, `DEPH`, `ADEPZZ01`, `DEPHPR01` |

The [SeaDataNet harmonization notebook](../harmonization/physics/seadatanet.ipynb) has the full list of columns for each parameter.

## Main columns

| Column | Content |
|---|---|
| `SDN_EDMO_CODE`, `SDN_LOCAL_CDI_ID` | The identifier of the data centre and of the dataset. |
| `SDN_CRUISE`, `SDN_STATION` | The cruise and the station. |
| `TIME` | The time of the measurement. |
| `LATITUDE`, `LONGITUDE` | The position. |
| `TEMPPR01_SEADATANET_QC` | The quality flag of each value. |
| `TEMPPR01.units`, `TEMPPR01.long_name` | The unit and the description of each variable. |
| `.featureType` | The type of the dataset, for example `profile`. |

A quality flag is the character code of the SeaDataNet flag.
The number `49` is the flag `1`, which means good.

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Get temperature and salinity in a region

This query gets the values of two common columns in the North Sea for one month.

```python
df = client.sql_query("""
    SELECT "SDN_EDMO_CODE", "SDN_LOCAL_CDI_ID", "TIME", "LATITUDE", "LONGITUDE",
           "DEPTH", "PRES", "TEMPPR01", "TEMPPR01_SEADATANET_QC", "PSALPR01"
    FROM "seadatanet"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
      AND "TEMPPR01" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Use more than one column for a parameter

`coalesce` returns its first argument that is not null.
This query reads the temperature from four columns and the depth from pressure or depth.

```python
df = client.sql_query("""
    SELECT "TIME", "LATITUDE", "LONGITUDE",
           coalesce(pressure_to_depth_teos_10(coalesce("PRES", "PRESPR01"), "LATITUDE"),
                    "DEPTH", "ADEPZZ01") AS "DEPTH_M",
           coalesce("TEMPPR01", "TEMPST01", "TEMPCC01", "PSSTTS01") AS "TEMPERATURE"
    FROM "seadatanet"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
      AND coalesce("TEMPPR01", "TEMPST01", "TEMPCC01", "PSSTTS01") IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Read a quality flag as text

`cast_int8_as_char` converts the character code to the flag.
The flag columns of this table are numbers of the type double, so the query casts them first.

```python
df = client.sql_query("""
    SELECT cast_int8_as_char(try_arrow_cast("TEMPPR01_SEADATANET_QC", 'Int8')) AS "FLAG",
           count("TEMPPR01") AS "VALUES"
    FROM "seadatanet"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN -4.0 AND 9.0
      AND "LATITUDE" BETWEEN 51.0 AND 61.0
    GROUP BY 1
""").to_pandas_dataframe()
print(df)
```
