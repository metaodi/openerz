#!/usr/bin/env node
'use strict';

/*
 * Export the OpenERZ data as Parquet files (calendar.parquet, station.parquet)
 * for the DuckDB backend (DB_BACKEND=duckdb).
 *
 * Usage:
 *   node export_parquet.js [--out <dir>]                  from csv/<region>/<region>.csv and
 *                                                         csv/<region>/<region>_stationen.csv
 *                                                         (run ./generate_csvs.sh first)
 *   node export_parquet.js --from-dump <dump.sql> [--out <dir>]
 *                                                         from a pg_dump (e.g. for the test fixtures)
 *
 * The output has the same schema and deduplication as the Postgres tables
 * created by update_database.py.
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { DuckDBInstance } = require('@duckdb/node-api');

const DIR = __dirname;

const CALENDAR_COLUMNS = ['region', 'zip', 'area', 'station', 'waste_type', 'col_date', 'description'];
const STATION_COLUMNS = ['region', 'zip', 'name', 'oil', 'metal', 'glass', 'textile', 'description'];

function parseArgs(argv) {
    const args = { out: path.join(DIR, 'data'), fromDump: null };
    for (let i = 0; i < argv.length; i++) {
        if ('--out' === argv[i]) {
            args.out = argv[++i];
        } else if ('--from-dump' === argv[i]) {
            args.fromDump = argv[++i];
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

function stationSelect(source) {
    return `
        SELECT
            region,
            coalesce(zip, '') AS zip,
            name,
            ${bool('oil')},
            ${bool('metal')},
            ${bool('glass')},
            ${bool('textile')},
            coalesce(description, '') AS description
        FROM ${source}
        WHERE region IS NOT NULL AND name IS NOT NULL
        QUALIFY row_number() OVER (PARTITION BY region, name) = 1
        ORDER BY region, name
    `;
}

// columns are matched by name (union_by_name), not by position
function csvSource(files) {
    return `read_csv(${sqlList(files)}, header = true, all_varchar = true, union_by_name = true)`;
}

// decode a field of the COPY text format (\N = NULL, backslash escapes)
function decodeCopyField(field) {
    if ('\\N' === field) {
        return null;
    }
    const escapes = { n: '\n', t: '\t', r: '\r', b: '\b', f: '\f', v: '\v', '\\': '\\' };
    return field.replace(/\\(.)/g, (m, c) => (c in escapes ? escapes[c] : c));
}

// extract the `COPY public.<table> ... FROM stdin;` blocks of a pg_dump into NDJSON files
function extractDump(dumpFile, tmpDir) {
    const lines = fs.readFileSync(dumpFile, 'utf8').split('\n');
    const result = {};
    let current = null;
    let columns = [];
    let rows = [];
    lines.forEach((line) => {
        const match = line.match(/^COPY public\.(\w+) \((.*)\) FROM stdin;$/);
        if (match) {
            current = match[1];
            columns = match[2].split(', ');
            rows = [];
        } else if (current && '\\.' === line) {
            const file = path.join(tmpDir, `${current}.ndjson`);
            fs.writeFileSync(file, rows.join('\n') + '\n');
            result[current] = file;
            current = null;
        } else if (current) {
            const values = line.split('\t').map(decodeCopyField);
            rows.push(JSON.stringify(Object.fromEntries(columns.map((c, i) => [c, values[i]]))));
        }
    });
    return result;
}

function jsonSource(file, columns) {
    const cols = columns.map((c) => `${sqlString(c)}: 'VARCHAR'`).join(', ');
    return `read_json(${sqlString(file)}, format = 'newline_delimited', columns = {${cols}})`;
}

function sources(args) {
    if (args.fromDump) {
        const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), 'openerz-dump-'));
        const dump = extractDump(args.fromDump, tmpDir);
        return {
            calendarSource: jsonSource(dump.calendar, CALENDAR_COLUMNS),
            stationSource: jsonSource(dump.station, STATION_COLUMNS)
        };
    }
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
    const { calendarSource, stationSource } = sources(args);

    const instance = await DuckDBInstance.create(':memory:');
    const connection = await instance.connect();
    // dates without time zone are interpreted as midnight UTC (same as on Heroku Postgres)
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
