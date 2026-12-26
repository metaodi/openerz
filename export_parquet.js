#!/usr/bin/env node
'use strict';

/*
 * Export the OpenERZ data as Parquet files (calendar.parquet, station.parquet)
 * that the API loads into DuckDB.
 *
 * Usage:
 *   node export_parquet.js [--out <dir>]                  from csv/<region>/<region>.csv and
 *                                                         csv/<region>/<region>_stationen.csv
 *                                                         (run ./generate_csvs.sh first)
 */

const fs = require('fs');
const path = require('path');
const { DuckDBInstance } = require('@duckdb/node-api');
const { ALWAYS, OPTIONAL } = require('./lib/station_types');

const DIR = __dirname;

function parseArgs(argv) {
    const args = { out: path.join(DIR, 'data') };
    for (let i = 0; i < argv.length; i++) {
        if ('--out' === argv[i]) {
            args.out = argv[++i];
        } else {
            throw new Error(`Unknown argument ${argv[i]}`);
        }
    }
    return args;
}

function sqlString(value) {
    return `'${String(value).replace(/'/g, '\'\'')}'`;
}

function sqlList(values) {
    return `[${values.map(sqlString).join(', ')}]`;
}

function regions() {
    return fs.readdirSync(path.join(DIR, 'config', 'regions'))
        .filter((f) => f.endsWith('.yml'))
        .map((f) => path.basename(f, '.yml'))
        .sort();
}

function existing(files) {
    return files.filter((f) => fs.existsSync(f));
}

// SELECT statements that normalize the raw (all varchar) input to the final schema
function calendarSelect(source) {
    return `
        SELECT
            region,
            coalesce(zip, '') AS zip,
            coalesce(area, '') AS area,
            coalesce(station, '') AS station,
            waste_type,
            CAST(col_date AS TIMESTAMPTZ) AS col_date,
            coalesce(description, '') AS description
        FROM ${source}
        WHERE region IS NOT NULL AND col_date IS NOT NULL
        QUALIFY row_number() OVER (
            PARTITION BY region, coalesce(area, ''), waste_type, CAST(col_date AS TIMESTAMPTZ)
        ) = 1
        ORDER BY region, col_date, waste_type, area
    `;
}

function bool(col) {
    return `(lower(trim(${col})) IN ('true', 't', '1', 'yes')) AS ${col}`;
}

// an empty value stays NULL (unknown)
function optionalBool(col) {
    return `(lower(nullif(trim(${col}), '')) IN ('true', 't', '1', 'yes')) AS ${col}`;
}

function stationSelect(source) {
    // the columns exist even if none of the CSVs has them
    const optionalColumns = OPTIONAL.map((col) => `NULL::VARCHAR AS ${col}`).join(', ');
    return `
        SELECT
            region,
            coalesce(zip, '') AS zip,
            name,
            ${ALWAYS.map(bool).join(',\n            ')},
            ${OPTIONAL.map(optionalBool).join(',\n            ')},
            coalesce(description, '') AS description
        FROM (
            SELECT * FROM ${source}
            UNION ALL BY NAME
            SELECT ${optionalColumns} WHERE false
        )
        WHERE region IS NOT NULL AND name IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY region, name) = 1
        ORDER BY region, name
    `;
}

// columns are matched by name (union_by_name), not by position
function csvSource(files) {
    return `read_csv(${sqlList(files)}, header = true, all_varchar = true, union_by_name = true)`;
}

function sources() {
    const regionList = regions();
    const calendarFiles = existing(regionList.map((r) => path.join(DIR, 'csv', r, `${r}.csv`)));
    const stationFiles = existing(regionList.map((r) => path.join(DIR, 'csv', r, `${r}_stationen.csv`)));
    if (0 === calendarFiles.length) {
        throw new Error('No calendar CSVs found, run ./generate_csvs.sh first');
    }
    console.log(`Using ${calendarFiles.length} calendar and ${stationFiles.length} station CSVs`);
    return {
        calendarSource: csvSource(calendarFiles),
        stationSource: csvSource(stationFiles)
    };
}

async function main() {
    const args = parseArgs(process.argv.slice(2));
    fs.mkdirSync(args.out, { recursive: true });
    const { calendarSource, stationSource } = sources();

    const instance = await DuckDBInstance.create(':memory:');
    const connection = await instance.connect();
    // dates without time zone are interpreted as midnight UTC
    await connection.run('SET TimeZone = \'UTC\'');

    const exports = [
        ['calendar', calendarSelect(calendarSource)],
        ['station', stationSelect(stationSource)]
    ];
    for (const [table, select] of exports) {
        const target = path.join(args.out, `${table}.parquet`);
        await connection.run(`CREATE TABLE ${table} AS ${select}`);
        await connection.run(`COPY ${table} TO ${sqlString(target)} (FORMAT parquet, COMPRESSION zstd)`);
        const count = await connection.runAndReadAll(`SELECT COUNT(*) AS c FROM ${table}`);
        console.log(`Wrote ${count.getRowObjectsJS()[0].c} rows to ${target}`);
    }
    connection.closeSync();
    instance.closeSync();
}

main().catch((err) => {
    console.error(err);
    process.exit(1);
});
