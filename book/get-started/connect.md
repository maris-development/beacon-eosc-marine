# Connect

## Make a client

```python
import os
from beacon_api import Client

client = Client(
    "https://beacon-eosc-marine.d4science.org/",
    jwt_token=os.environ["BEACON_TOKEN"],
)
client.check_status()
```

`check_status()` shows the Beacon version of the instance.
An error here means that the address or the token is not correct.

## List the tables

```python
tables = client.list_tables()
print(sorted(tables))
```

Each source is one table.
[Query a source](../sources/index.md) describes each table.

## Look at the columns of a table

```python
schema = tables["argo"].get_table_schema_arrow()
print(len(schema), "columns")
for field in list(schema)[:20]:
    print(field.name, field.type)
```

A table can have many columns. The table `seadatanet` has more than 150 000 columns.
Search the column names to find a variable.

```python
for field in schema:
    if "TEMP" in field.name and "." not in field.name:
        print(field.name, field.type)
```

## Column names

| Column name | Content | Example |
|---|---|---|
| A variable name | The values of the variable. | `TEMP` |
| A variable name, a dot, an attribute name | An attribute of the variable. | `TEMP.units` |
| A dot and an attribute name | A global attribute of the source file. | `.featureType` |

```{note}
The Python package shows a warning for each column with a list type.
You can ignore this warning.
```
