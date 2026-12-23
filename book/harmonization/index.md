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
   | `BEACON_URL` | Yes | The address of the EOSC-Marine Beacon instance: `https://beacon-eosc-marine.d4science.org/` |
   | `BEACON_TOKEN` | No | The access token, if the instance needs one. |
   | `BEACON_TABLE_<SOURCE>` | No | The table of the source, for example `BEACON_TABLE_ARGO`. Each notebook shows its variable. |
   | `SNAPSHOT_DATE` | Yes | The date of the source snapshot, for example `2026-01-14T00:00:00Z`. |

3. Run all cells.

Each notebook has one SQL query.
A loop runs the query for each year from 1950 to the current year.

## The source tables

One Beacon instance holds all sources. Each source has its own table.

| Notebook | Default table | Variable |
|---|---|---|
| Argo | `argo` | `BEACON_TABLE_ARGO` |
| CORA profiles | `cora_pr` | `BEACON_TABLE_CORA_PR` |
| CORA time series | `cora_ts` | `BEACON_TABLE_CORA_TS` |
| SeaDataNet | `seadatanet` | `BEACON_TABLE_SEADATANET` |
| World Ocean Database (physics and eutrophication) | `wod` | `BEACON_TABLE_WOD` |
| CMEMS BGC | `cmems_bgc` | `BEACON_TABLE_CMEMS_BGC` |
| EMODnet Chemistry | `emodnet_chemistry` | `BEACON_TABLE_EMODNET_CHEMISTRY` |

Set the variable only if your instance uses a different table name.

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

## Known problems on the instance

Each query ran on the EOSC-Marine instance on 2026-12-23 for June 2015, in two regions and with no row limit.
Six of the eight queries gave a result in the two regions.

| Notebook | Problem |
|---|---|
| CMEMS BGC | The query fails in the two regions with the message "the selected variables have no common grid". |
| SeaDataNet | The query fails in the North Sea with the message "Cannot merge non-nullable field 'attrs'". It gives a result in the Mediterranean Sea. |

The two messages come from the storage layer of the instance, not from the SQL.
A full run for all years is not done.
