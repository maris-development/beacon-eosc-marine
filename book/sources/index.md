# Query a source

One Beacon instance holds one table for each source.
Each table keeps the column names of its source files.
Each page in this part shows the main columns of one table and a query that works.

| Table | Source | Content | Page |
|---|---|---|---|
| `argo` | Euro-Argo | Profiles from Argo floats. | [Argo](argo.md) |
| `cora_pr` | CMEMS CORA | In-situ profiles of temperature and salinity. | [CORA](cora.md) |
| `cora_ts` | CMEMS CORA | In-situ time series of temperature and salinity. | [CORA](cora.md) |
| `seadatanet` | SeaDataNet | The CDI temperature and salinity collection. | [SeaDataNet](seadatanet.md) |
| `wod` | NOAA | The World Ocean Database. | [World Ocean Database](wod.md) |
| `cmems_bgc` | CMEMS | In-situ biogeochemistry. | [CMEMS BGC](cmems-bgc.md) |
| `emodnet_chemistry` | EMODnet Chemistry | The eutrophication collection. | [EMODnet Chemistry](emodnet-chemistry.md) |

## Main columns of each table

| Table | Time | Latitude | Longitude | Depth or pressure |
|---|---|---|---|---|
| `argo` | `JULD` | `LATITUDE` | `LONGITUDE` | `PRES` |
| `cora_pr` | `TIME` | `LATITUDE` | `LONGITUDE` | `PRES`, `DEPH` |
| `cora_ts` | `TIME` | `LATITUDE` | `LONGITUDE` | `PRES`, `DEPH` |
| `seadatanet` | `TIME` | `LATITUDE` | `LONGITUDE` | `PRES`, `DEPTH` and other P01 codes |
| `wod` | `time` | `lat` | `lon` | `z` |
| `cmems_bgc` | `TIME` | `LATITUDE` | `LONGITUDE` | `PRES`, `DEPH` |
| `emodnet_chemistry` | `yyyy-mm-ddThh:mm:ss.sss`, `time_ISO8601` | `Latitude` | `Longitude` | `Depth` |

The names are different in each table, and so are the units and the quality flags.
The [harmonization notebooks](../harmonization/index.md) show how MARIS maps each table to common columns.

## Rules for each query

- Put each column name in double quotes. The names are case-sensitive.
- Add a time filter and a position filter. A table can hold billions of rows.
- Use `LIMIT` when you look at a table for the first time.
