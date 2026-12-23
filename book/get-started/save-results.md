# Save the results

Beacon writes the result of a query in the format that you select.

| Method | Format | Use |
|---|---|---|
| `to_pandas_dataframe()` | pandas DataFrame | Work with the result in Python. |
| `to_parquet(path)` | Parquet | Keep a large result. The file is small and fast to read. |
| `to_csv(path)` | CSV | Open the result in a spreadsheet. |
| `to_netcdf(path)` | NetCDF | Use the result in tools that read NetCDF. |

## Connect

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
```

## Make the query

Each example on this page uses this query.

```python
query = client.sql_query("""
    SELECT "PLATFORM_NUMBER", "JULD", "LATITUDE", "LONGITUDE", "PRES", "TEMP", "PSAL"
    FROM "argo"
    WHERE "JULD" >= '2020-01-01T00:00:00Z'
      AND "JULD" < '2020-01-02T00:00:00Z'
      AND "LONGITUDE" BETWEEN -6.0 AND 36.0
      AND "LATITUDE" BETWEEN 30.0 AND 46.0
""")
```

## Write a Parquet file

```python
query.to_parquet("argo_subset.parquet")
```

Read the file with pandas.

```python
import pandas as pd

df = pd.read_parquet("argo_subset.parquet")
print(len(df), "rows")
```

## Write a CSV file

```python
query.to_csv("argo_subset.csv")
```

## Write a NetCDF file

```python
query.to_netcdf("argo_subset.nc")
```

The [export guide](https://docs.beacon-datalake.org/docs/2.1.0/guides/export-results) of the Beacon documentation describes each format.
