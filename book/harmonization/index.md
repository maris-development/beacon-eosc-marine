# How we merge

Each data source has its own column names, units and quality flags.
Harmonization maps each source to one common set of columns.
MARIS makes the merged products from the harmonized data.

You do not need these notebooks to use the merged products.
Read them to see how a merged value relates to its source value.

## The common columns

Each notebook keeps the source columns and adds common columns.
A common column has the prefix `COMMON_`.

| Column group | Example | Content |
|---|---|---|
| Time and position | `COMMON_TIME`, `COMMON_LATITUDE`, `COMMON_LONGITUDE` | The same name and unit for each source. |
| Depth | `COMMON_DEPTH`, `COMMON_DEPTH_QC` | Depth in metres. A function converts pressure to depth. |
| Parameter | `COMMON_TEMPERATURE`, `COMMON_TEMPERATURE_QC` | The value and its quality flag. |
| Vocabulary | `COMMON_TEMPERATURE_P01`, `COMMON_PLATFORM_L06` | NERC vocabulary codes for parameter, unit, instrument and platform. |
| Origin | `SOURCE_BDI`, `SOURCE_BDI_DATASET_ID` | The source instance and the source dataset. |

Mapping functions in Beacon supply the vocabulary codes.
The [function reference](https://docs.beacon-datalake.org/docs/2.1.0/sql/function-reference) describes each function.

## How to run a notebook

1. Install the packages.

   ```bash
   pip install -r requirements.txt
   ```

2. Set the environment variables.

   | Variable | Necessary | Content |
   |---|---|---|
   | `BEACON_URL` | Yes | The address of the Beacon instance of the source. |
   | `BEACON_TOKEN` | No | The access token, if the instance needs one. |
   | `BEACON_TABLE` | No | The table name. The default is `default`. |
   | `SNAPSHOT_DATE` | Yes | The date of the source snapshot, for example `2026-01-14T00:00:00Z`. |

3. Run all cells.

Each notebook has one SQL query.
A loop runs the query for each year from 1950 to the current year.

## The output

Each notebook writes one Parquet file for each year: `output/<source>_<year>.parquet`.
The last cell prints the years that failed.

MARIS loads the Parquet files into the merged Beacon instance.
This step is not in this repository.

## The notebooks

Physics (temperature and salinity):

- Argo
- CORA profiles
- CORA time series
- SeaDataNet
- World Ocean Database

Eutrophication (chlorophyll, oxygen and nutrients):

- CMEMS BGC
- EMODnet Chemistry
- World Ocean Database
