# SymChange field data

Records of bird capture and blood sampling, written by the page "SymChange bird capture".

## What is in this repository

| Path | Content |
|---|---|
| `data/capture_<device>.csv` | One table per device, one row per record. Written by the device itself. |
| `data/devices.json` | The devices and the first UID number of each. Written at the setup of a device. |
| `merged/capture_all.csv` | All device tables in one, made by `tools/merge_capture.py` |
| `merged/duplicate_uids.csv` | UIDs that occur more than once, to be checked |
| `tools/merge_capture.py` | Merges the device tables (Python 3, no packages needed) |
| `.github/workflows/merge-capture.yml` | Runs the merge four times a day and on request |

## Rules of the upload

- A device only ever writes its own file.
- A record changed on the device replaces its row at the next upload.
- A record deleted on the device disappears from the file at the next upload. The history of the repository keeps every earlier state.
- A row corrected directly in this repository stays as corrected, as long as the same record is not changed on the device afterwards. Corrections are safest on the device, or after the season.
- Rows the device does not know are never removed by it.
- Do not open and save the CSV files of this repository with Excel. With German settings Excel reads values such as 12.5 as dates and saves decimal commas. To look at a table in Excel, import a copy through Data, From Text/CSV.

## UID numbers

A UID is the country code, the year of the date and a running number, for example `BT-2027-0001`.
Each device counts in its own block so that two devices without a connection never give the same
UID. `data/devices.json` lists the blocks; a new device takes the next free one. `block_size` in that
file sets the size of new blocks (2000 if nothing else is written there).

## Merging

    python3 tools/merge_capture.py

writes `merged/capture_all.csv` and `merged/duplicate_uids.csv`. If the same record is in several
device files, the version changed last is kept. Tables written by an older version of the page
have fewer columns; their rows are kept and the missing cells stay empty.

## Format of the tables

Text is UTF-8. The cells are separated by semicolons, and decimals use a point. A cell that holds
a semicolon, a quotation mark or a line break stands in quotation marks (in the device tables also
a cell that holds a comma).

Versions of the page up to 1.1.0 wrote commas between the cells. The page and the merge script read
both kinds. A device table with commas is written anew with semicolons at the next upload of its
device; the merged table always has semicolons.

In R: `read.csv("merged/capture_all.csv", sep = ";")` (not `read.csv2`, which expects decimal commas).

## Columns

The columns follow the paper sheet, row by row, then nine technical columns.

| Column | Content |
|---|---|
| `uid` | Record identifier: country code, year of the date, running number (BT-2027-0001) |
| `observer` | Observer |
| `country` | Country, English name |
| `province` | Province |
| `city_town` | City/Town |
| `location` | Location |
| `elevation_m` | Elevation above sea level in m, whole metres |
| `east_longitude` | East: longitude in decimal degrees (WGS84), negative = west |
| `north_latitude` | North: latitude in decimal degrees (WGS84), negative = south |
| `habitat` | Habitat |
| `temperature_c` | Temperature in °C |
| `weather` | Weather |
| `plot` | Plot |
| `net` | Net |
| `round` | Round |
| `date` | Date, YYYY-MM-DD (day, month and year of the sheet) |
| `time` | Time, HH:MM, 24 hours, local time of the device (hour and minute of the sheet) |
| `ring` | Ring |
| `species` | Species |
| `fat_score` | Fat score |
| `age` | Age |
| `skull_ossification` | Skull ossification |
| `muscle_score` | Muscle score |
| `sex` | Sex |
| `body_mass_g` | Body mass in g |
| `brood_patch` | Brood patch: Y, N or empty |
| `bag_mass_g` | Bag mass in g |
| `bill_length_mm` | Bill length in mm |
| `bill_height_mm` | Bill height in mm |
| `bill_width_mm` | Bill width in mm |
| `uropygial_height_mm` | Uropyg. height in mm |
| `uropygial_width_mm` | Uropyg. width in mm |
| `uropygial_length_mm` | Uropyg. length in mm |
| `tarsus_r_1_mm` … `tarsus_r_5_mm` | Tarsus R, five repeated measurements in mm |
| `tarsus_l_1_mm` … `tarsus_l_5_mm` | Tarsus L, five repeated measurements in mm |
| `p3_r_1_mm` … `p3_r_5_mm` | p3 R, five repeated measurements in mm |
| `p3_l_1_mm` … `p3_l_5_mm` | p3 L, five repeated measurements in mm |
| `wing_r_1_mm` … `wing_r_5_mm` | Wing R, five repeated measurements in mm |
| `wing_l_1_mm` … `wing_l_5_mm` | Wing L, five repeated measurements in mm |
| `ticks` | Ticks |
| `feathermites` | Feathermites |
| `louseflies` | Louseflies |
| `mites` | Mites |
| `blood_taken` | Blood taken: Y, N or empty |
| `smear` | Smear: Y, N or empty |
| `playback` | Playback: Y, N or empty |
| `remarks` | Remarks (photos, labels, …) |
| `country_code` | ISO 3166-1 code of the country, two letters; empty if the country was typed freely |
| `gps_accuracy_m` | Accuracy in m reported by the device when the coordinates were taken from it; empty if typed by hand |
| `elevation_source` | Where the elevation comes from: `device` = height as the device reported it (iPhone, iPad, Mac: above sea level); `device-geoid` = height reported above the WGS84 ellipsoid (Android) minus the geoid height (EGM96); `manual` = typed by hand; empty = no elevation, or record written by version 1.0.0 |
| `elevation_accuracy_m` | Accuracy of the height in m as reported by the device; empty if typed by hand or not reported |
| `device` | Name of the device that created the record |
| `record_id` | Technical key of the record; never changes, also when the UID is corrected |
| `created_at` | When the record was saved first, local time with offset to UTC |
| `modified_at` | When the record was changed last |
| `app_version` | Version of the page that wrote the record |
