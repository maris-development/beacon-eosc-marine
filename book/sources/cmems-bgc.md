# CMEMS BGC

The table `cmems_bgc` holds the in-situ biogeochemistry collection of the Copernicus Marine Service (CMEMS).
It has chlorophyll, oxygen and nutrients from many platform types.

## Main columns

| Column | Content |
|---|---|
| `.platform_code` | The code of the platform. |
| `TIME` | The time of the measurement. |
| `LATITUDE`, `LONGITUDE` | The position. |
| `PRES`, `DEPH` | Pressure in decibar and depth in metres. |
| `CPHL` | Chlorophyll-a. |
| `DOX1`, `DOX2`, `DOXY` | Dissolved oxygen, in different units. |
| `NTRA`, `PHOS`, `SLCA` | Nitrate, phosphate and silicate. |
| `TEMP`, `PSAL` | Temperature and salinity. |
| `CPHL_QC` | The quality flag of each value, as a number. The flag `1` means good. |
| `CPHL.units`, `CPHL.long_name` | The unit and the description of each variable. |

The table has more than 4000 columns. Most columns are attributes.

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Get chlorophyll in a region

This query gets the chlorophyll values in the Baltic Sea for one month.

```python
df = client.sql_query("""
    SELECT ".platform_code", "TIME", "LATITUDE", "LONGITUDE", "PRES", "DEPH",
           "CPHL", "CPHL_QC", "CPHL.units"
    FROM "cmems_bgc"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN 9.0 AND 30.0
      AND "LATITUDE" BETWEEN 53.0 AND 66.0
      AND "CPHL" IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

## Read the unit of a variable

The oxygen columns `DOX1`, `DOX2` and `DOXY` have different units.
Read the unit of each column before you mix the values.

```python
df = client.sql_query("""
    SELECT DISTINCT "CPHL.units", "DOX1.units", "DOX2.units", "DOXY.units"
    FROM "cmems_bgc"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN 9.0 AND 30.0
      AND "LATITUDE" BETWEEN 53.0 AND 66.0
""").to_pandas_dataframe()
print(df)
```

## Get oxygen in a region

```python
df = client.sql_query("""
    SELECT "TIME", "LATITUDE", "LONGITUDE", "PRES", "DEPH",
           "DOX1", "DOX2", "DOXY"
    FROM "cmems_bgc"
    WHERE "TIME" >= '2015-06-01T00:00:00Z'
      AND "TIME" < '2015-07-01T00:00:00Z'
      AND "LONGITUDE" BETWEEN 9.0 AND 30.0
      AND "LATITUDE" BETWEEN 53.0 AND 66.0
      AND coalesce("DOX1", "DOX2", "DOXY") IS NOT NULL
""").to_pandas_dataframe()
print(len(df), "rows")
```

```{note}
In some source files, the variables of a query do not have a common grid.
The table skips these files for that query.
```

The [CMEMS BGC harmonization notebook](../harmonization/eutrophication/bgc.ipynb) shows the unit conversions and the full mapping.
