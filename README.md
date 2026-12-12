# SymChange field data

Records of bird capture and blood sampling, written by the page "SymChange bird capture".

## What is in this repository

| Path | Content |
|---|---|
| `data/capture_<device>.csv` | One table per device, written by the device itself: one row per uploaded version of a record |
| `data/devices.json` | The devices and the first UID number of each. Written at the setup of a device. |
| `merged/capture_all.csv` | **The table for analysis:** all records as they stand, one row per record |
| `merged/capture_history.csv` | Every uploaded version of every record, deleted ones included |
| `merged/duplicate_uids.csv` | UIDs that occur more than once, to be checked |
| `tools/merge_capture.py` | Writes the three tables in `merged` (Python 3, no packages needed) |
| `tools/new_observer.py` | Invites a further observer: token, setup link, e-mail draft (Python 3, no packages needed) |
| `tools/observer_settings.json`, `tools/invitation_template.txt` | Written by `new_observer.py` at its first run: address of the page and repository; text of the e-mail. No secrets. |
| `.github/workflows/merge-capture.yml` | Runs the merge four times a day and on request |

## Rules of the upload

- A device only ever writes its own file, and it only adds rows to it. No row is changed or removed.
- A record changed on the device after its upload gets a further row with the next `revision` (1, 2, 3 …).
- A record deleted on the device gets a further row with the time of the deletion in `deleted_at`.
- So a device table can hold several rows per record. For analysis use `merged/capture_all.csv`.
- Corrections belong on the device. A row changed by hand in this repository stays as changed, but a later change on the device counts as the newer version.
- Do not open and save the CSV files of this repository with Excel. With German settings Excel reads values such as 12.5 as dates and saves decimal commas. To look at a table in Excel, import a copy through Data, From Text/CSV.

## UID numbers

A UID is the country code, the year of the date and a running number, for example `BT-2027-0001`.
Each device counts in its own block so that two devices without a connection never give the same
UID. `data/devices.json` lists the blocks; a new device takes the next free one. `block_size` in that
file sets the size of new blocks (2000 if nothing else is written there).

## Merging

    python3 tools/merge_capture.py

writes the three tables in `merged`:

- `capture_all.csv`: one row per record, its newest version (the one changed last). Deleted records are
  left out. Additional columns: `revision`, `source_file`.
- `capture_history.csv`: every uploaded version. Additional columns: `revision`, `deleted_at`, `state`
  (`current`, `earlier` or `deleted`), `source_file`.
- `duplicate_uids.csv`: records whose UID occurs more than once.

Records are told apart by `record_id`, never by the UID: two birds that were given the same UID by
mistake stay two rows. Tables written by another version of the page have other columns. Their rows
are kept, and cells a table does not have stay empty. The columns stand in the order of the newest
version of the page; columns that only older tables have (for example `p3_r_1_mm` to `p3_r_5_mm` of
versions up to 1.2.0) follow at the end.

## Inviting an observer

    python3 tools/new_observer.py

asks for the name and the e-mail address, opens the page of GitHub for a token of this person, checks
the token you paste and opens the e-mail with the setup link as a draft. The token is written nowhere.
The guide for the administrator, section 1, describes the steps.

## Format of the tables

Text is UTF-8. The cells are separated by semicolons, and decimals use a point. A cell that holds
a semicolon, a quotation mark or a line break stands in quotation marks (in the device tables also
a cell that holds a comma).

Versions of the page up to 1.1.0 wrote commas between the cells. The page and the merge script read
both kinds. A device table with commas is written anew with semicolons once, at the next upload of its
device; the merged tables always have semicolons.

A device table begun by an earlier version of the page keeps its columns where they are. Columns that
came later stand at the end of its header, and older rows are shorter. Always go by the names of the
columns, not by their position.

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
| `plot` | Plot |
| `net` | Net |
| `round` | Round |
| `temperature_c` | Temperature in °C |
| `weather` | Weather |
| `date` | Date, YYYY-MM-DD (day, month and year of the sheet) |
| `time` | Time, HH:MM, 24 hours, local time of the device (hour and minute of the sheet) |
| `ring` | Ring |
| `species` | Species |
| `fat_score` | Fat score, 1 to 8 |
| `species_en` | English name of the species (Sp. EN on the sheet) |
| `skull_ossification` | Skull ossification |
| `muscle_score` | Muscle score, 0 to 3 |
| `age` | Age: ad, immat or other text |
| `body_mass_g` | Body mass in g |
| `brood_patch` | Brood patch: Y, N or empty |
| `sex` | Sex: F (female), M (male) or indet |
| `bag_mass_g` | Bag mass in g |
| `bill_length_mm` | Bill length in mm |
| `bill_width_mm` | Bill width in mm |
| `bill_height_mm` | Bill height in mm |
| `uropygial_height_mm` | Uropyg. height in mm |
| `uropygial_width_mm` | Uropyg. width in mm |
| `uropygial_length_mm` | Uropyg. length in mm |
| `tarsus_r_1_mm` … `tarsus_r_5_mm` | Tarsus R, five repeated measurements in mm |
| `tarsus_l_1_mm` … `tarsus_l_5_mm` | Tarsus L, five repeated measurements in mm |
| `p3_r_mm` | p3 right in mm, one measurement |
| `p3_l_mm` | p3 left in mm, one measurement |
| `wing_r_mm` | Wing right in mm, one measurement |
| `wing_l_mm` | Wing left in mm, one measurement |
| `ticks` | Ticks |
| `feathermites` | Feathermites |
| `louseflies` | Louseflies |
| `mites` | Mites |
| `blood_taken` | Blood taken: Y, N or empty |
| `smear` | Smear: Y, N or empty |
| `playback` | Playback: Y, N or empty |
| `faeces_taken` | Faeces taken (microbiome): Y, N or empty |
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

Device tables end with two more columns:

| Column | Content |
|---|---|
| `revision` | 1 for the first uploaded version of a record, 2, 3 … for every later one |
| `deleted_at` | Time of the deletion in the row that marks a record as deleted on its device; otherwise empty |
