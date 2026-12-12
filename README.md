[![Build Status](https://github.com/metaodi/openerz/workflows/Build%20OpenERZ/badge.svg)](https://github.com/metaodi/openerz/actions?query=workflow%3A%22Build+OpenERZ%22)

**Access the public API here: [https://openerz.metaodi.ch](https://openerz.metaodi.ch)**

**Anleitung für OpenERZ auf Deutsch: [https://metaodi.ch/openerz/](https://metaodi.ch/openerz/)**

Usage examples
==============

Get all **organic** waste collections in **Wollishofen** (zip code 8038) as **JSON** sorted by descending **date**:

```
https://openerz.metaodi.ch/api/calendar.json?zip=8038&types=organic&sort=date:desc&offset=0&limit=0&lang=de
```

Get all **cardboard** and **paper** collection date as **iCal** calendar (.ics) for **Thalwil** (zip code 8800) for **area B**:

```
https://openerz.metaodi.ch/api/calendar.ics?zip=8800&area=b&types=cardboard&types=paper&sort=date&offset=0&limit=0&lang=de
```

Get a printable **PDF** calendar (A4 landscape, one symbol per waste type) for **Thalwil area A** for **2027**:

```
https://openerz.metaodi.ch/api/calendar.pdf?region=thalwil&area=a&start=2027-01-01&end=2027-12-31&lang=de
```

Get all waste collections for **bulky goods** and **incombustibles** in **Basel (area F)** as **JSON** sorted by ascending **date**:

```
https://openerz.metaodi.ch/api/calendar.json?region=basel&area=f&types=bulky_goods&types=incombustibles&sort=date
```

Installation
============

If you want to run openerz yourself, here is how to set it up:

1. Clone this repository: `git clone git@github.com:metaodi/openerz.git`
1. Run `npm install`
1. Run `npm start`

Then open http://localhost:8080/doc (or whatever port you specified in your PORT env variable)

Testing
=======

```bash
npm test
```

Update data
===========

Each year, new waste collection data is released. 
Update the CSVs in the `csv` directory by replacing the data or running the provided scripts.

The data is served from Parquet files that are part of the Docker image on fly.io (see [Deployment](#deployment-flyio)).
To update the data in production, commit the new data to `main` (see below), this runs the GitHub workflow **Deploy to fly.io** (`deploy_fly.yml`).

Most regions are updated using Python scripts.
This project uses `uv` to manage dependencies and virtual envs.
To run scripts it's therefore recommended to use `uv run <script>` to run the script in the correct environment.

The calendar CSVs of script-based regions are frozen in `cache/` (see `cache:` in the region configs, used if `status: done`).
The cache files are part of the repository, so every data change is a commit (and can be reviewed in a pull request).
Set `OPENERZ_REFRESH=1` to make the scripts ignore the cache and download fresh data from the sources.
To update a region manually, run its script with `OPENERZ_REFRESH=1` (or with `status: in-progress`) and copy `csv/<region>/<region>.csv` to `cache/<region>.csv`.

Every change of `cache/` or `config/regions/` on `main` deploys the new data to fly.io.

Two scheduled GitHub workflows help to keep the data up to date:

* **Check data coverage** (`check_data_coverage.yml`, weekly): checks if the API has data at least 14 days into the future for each region and opens an issue (label `data-coverage`) for each region that is running out of data. The issue is closed automatically once new data is available. Run locally with `uv run check_data_coverage.py`.
* **Check for new data** (`refresh_data.yml`, on the 2nd and 16th of each month): downloads the data of all script-based regions from their sources, compares it with the cache (`compare_data.py`) and opens/updates a pull request (branch `data-update`, label `data-update`) with the changed cache files and a report. Merging the pull request deploys the new data. The repository setting "Allow GitHub Actions to create and approve pull requests" must be enabled.
  In the same workflow, the job "Check sources" (`check_sources.py`) asks Claude to look at the sources (PDF/website) of the rule-based regions whose config ends within 120 days. If a new calendar is published, it opens an issue (label `neue-quelldaten`), which is closed automatically once the config has been updated. Credentials via Workload Identity Federation (Claude Console → Workload identity → GitHub Actions, rule for `repo:metaodi/openerz:ref:refs/heads/main`, audience `https://api.anthropic.com`, scope `workspace:inference` is enough) with the repository variables `ANTHROPIC_FEDERATION_RULE_ID`, `ANTHROPIC_ORGANIZATION_ID`, `ANTHROPIC_WORKSPACE_ID` (needed unless the rule is bound to a single workspace) and optionally `ANTHROPIC_SERVICE_ACCOUNT_ID`; alternatively the secret `ANTHROPIC_API_KEY`. Without credentials the job is skipped; the model can be set with the repository variable `SOURCES_MODEL`. When started manually, the input `scope` selects the script-based regions, the rule-based regions or both. Try it locally with `uv run check_sources.py --dry-run` (shows the prompts without calling Claude).

The manual workflow **Research municipalities** (`research_sources.yml`) asks Claude to research the waste calendars of municipalities in `research/gemeinden.csv` that are not yet integrated: one municipality (name or BFS number), a canton and/or a district, optionally filtered by status, at most 20 per run (biggest first). The updated research columns are proposed as a pull request (label `research`). Credentials as above; the federation rule must allow this workflow. Locally: `uv run research_sources.py --kanton SO --bezirk Olten --dry-run`.

Deployment (fly.io)
===================

OpenERZ runs on [fly.io](https://fly.io) with an in-process [DuckDB](https://duckdb.org/) database.
The backend is selected with the `DB_BACKEND` env variable (`duckdb`, or `postgres` for the legacy PostgreSQL database).

With `DB_BACKEND=duckdb` the app loads `calendar.parquet` and `station.parquet` from `DATA_DIR` (default: `data/`) into memory on startup.

```bash
./generate_csvs.sh                        # generate the CSVs of all regions
node export_parquet.js --out data         # write data/calendar.parquet and data/station.parquet
DB_BACKEND=duckdb npm start
```

The tests can run against the Parquet fixtures in `test/fixtures` (no Docker/Postgres needed):

```bash
npm run test:duckdb
```

The fixtures are generated from `dump.sql`: `node export_parquet.js --from-dump dump.sql --out test/fixtures`.

For fly.io the Parquet files are part of the Docker image (`Dockerfile`, `fly.toml`), so there is no external database or storage.
The workflow **Deploy to fly.io** (`deploy_fly.yml`) runs lint and tests, generates the CSVs and Parquet files and deploys them together with the app (one machine in region `fra`).
It runs on every new GitHub release, on every data change on `main` (`cache/`, `config/regions/`) and manually (each data version is a fly release and can be rolled back).
Required secret: `FLY_API_TOKEN`.

To compare two deployments route by route (status, content type, redirects and JSON/ICS bodies), use `compare_api.py`:

```bash
uv run python compare_api.py https://openerz.metaodi.ch https://openerz.fly.dev --report report.md
```

The previous PostgreSQL setup on heroku (`deploy.yml`, `update_database.yml`, `load_data_in_database.sh`) is still available as manual fallback until heroku is shut down.

Add a new municipality
======================

If you want to add a new municipality to OpenERZ, you need to create a new directory in the [`csv` folder](https://github.com/metaodi/openerz/tree/main/csv) and a config file in the [`config/regions` folder](https://github.com/metaodi/openerz/tree/main/config/regions).

Then you either create a python script or fill out the config file to generate the CSV needed for the import in the database.

The details of the CSVs are described in the [README of the `csv` folder](https://github.com/metaodi/openerz/blob/main/csv/README.md).

Apart from the config file:
* Add the metadata of the municipality to the config file (`name`, `canton`, `bfs`, optionally `area_label`, `area_type` and `places`, see [`config/example.yml`](https://github.com/metaodi/openerz/blob/main/config/example.yml)), they are used by the API (`/api/regions.json`), the website and the PDF calendar
* Update the documentation in `csv/README.md`.
* Add the correct entries in `.gitignore` (e.g. if you provide a static station CSV file)
* Update the municipality count and list in `test/test.api.js`


## Generate the CSVs

### Python script

A python script is the easiest way to get and convert the data for a municipality.
It assumes that the data is available somewhere for download (e.g. as a CSV on an open data portal, or as a .ics on a municipality website).

There are plenty of examples of these scripts: [zurich.py](https://github.com/metaodi/openerz/blob/main/csv/zurich/zurich.py), [uster.py](https://github.com/metaodi/openerz/blob/main/csv/uster/uster.py), [basel.py](https://github.com/metaodi/openerz/blob/main/csv/basel/basel.py), [zimmerberg.py](https://github.com/metaodi/openerz/blob/main/csv/zimmerberg/zimmerberg.py).

### Config file

If no such data is available, it's probably best to create a config file for a municipality containing the "rules" to generate the calendar.

This contains information about what kind of waste collection is available, and on what schedule (e.g. "every first Saturday of the month", or "weekly every Friday").

Based on these rules the script [`generate_from_config.py`](https://github.com/metaodi/openerz/blob/main/csv/generate_from_config.py) is able to create a calendar CSV for the database import.

The config file is written in YAML and has this structure, use the `validate_config.py` script to validate the contents of all config files.

**Example:**

```yaml
region: <name>
zip: <zip>

collections:
  waste:
    - area: a
      schedule:
        - weekly every Friday
        - 2024-03-27 # Ersatzdatum für Karfreitag 
      exclude: ~
    - area: b
      schedule:
        - weekly every Thurday
        - 2024-05-08 # Ersatzdatum für Auffahrt
      exclude: ~
  
  organic:
    - schedule:
        - every 2nd and 4th Monday in Jan
        - every 1st and 3rd Monday in Feb
        - weekly every Monday from March until December
        - every 2nd and 4th Monday in Dec
        - 2024-04-03 # Ersatzdatum für Ostermontag
        - 2024-05-22 # Ersatzdatum für Pfingsmontag
      exclude: ~

  paper:
    - schedule:
        - every first Saturday of the month

  cardboard:
    - area: a
      schedule:
        - every first Wednesday of the month
        - 2024-05-06 # Ersatzdatum für 1. Mai
    - area: b
      schedule:
        - every 2nd Wednesday of the month

exclude:
  - 2024-01-01 # Neujahr
  - 2024-01-02 # Berchtoldstag
  - 2024-03-29 # Karfreitag
  - 2024-04-01 # Ostermontag
  - 2024-05-01 # 1. Mai
  - 2024-05-09 # Auffahrt
  - 2024-05-20 # Pfingstmontag
  - 2024-08-01 # 1. August
  - 2024-12-25 # Weihnachten
  - 2024-12-26 # Stephanstag
```


There is an [`example.yml`](https://github.com/metaodi/openerz/blob/main/config/example.yml) as a reference.

If you use a python script to generate the CSV (i.e. if there is an official data source), then a minimal config file would look like this:

```yaml
region: zurich
start_date: 2023-01-01
end_date: 2024-12-31

collections:
  cardboard: ~
  cargotram: ~
  etram: ~
  metal: ~
  organic: ~
  paper: ~
  special: ~
  textile: ~
  waste: ~
```

This makes sure that an endpoint for the region (`zurich`) is generated and which types of collections this endpoint provides.



Release
=======

To create a new release follow these steps:

1. Update the version number in `package.json`
1. Run `npm install` to update `package-lock.json`
1. Update the `CHANGELOG.md`
1. Create a [new release/tag on GitHub](https://github.com/metaodi/openerz/releases)

The new release on GitHub triggers a deployment of the application to fly.io (https://openerz.metaodi.ch).

Credits
=======

The logo was created by sagit milshtein from the Noun Project (CC-BY 3.0)

<img src="https://openerz.metaodi.ch/static/logo.png" alt="OpenERZ-Logo" width="90"/>
