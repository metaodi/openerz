'use strict';

/*
 * In-process DuckDB backend.
 *
 * On startup the Parquet files `calendar.parquet` and `station.parquet` are loaded
 * from the directory DATA_DIR (default: `data/`) into an in-memory DuckDB database.
 * On fly.io the files are part of the Docker image, new data means a new deploy.
 */

const fs = require('fs');
const path = require('path');
const { DuckDBInstance, listValue, LIST, VARCHAR, BOOLEAN } = require('@duckdb/node-api');

const TABLES = ['calendar', 'station'];

var instancePromise;

function dataFile(table) {
    const dir = process.env.DATA_DIR || path.join(__dirname, '..', 'data');
    const file = path.resolve(dir, `${table}.parquet`);
    if (!fs.existsSync(file)) {
        throw new Error(`Parquet file ${file} not found (DATA_DIR=${dir})`);
    }
    return file;
}

function sqlString(value) {
    return `'${String(value).replace(/'/g, '\'\'')}'`;
}

async function load() {
    const instance = await DuckDBInstance.create(':memory:');
    const connection = await instance.connect();
    // dates are stored as midnight UTC, comparisons with 'YYYY-MM-DD' have to use UTC as well
    await connection.run('SET GLOBAL TimeZone = \'UTC\'');

    for (const table of TABLES) {
        const file = dataFile(table);
        await connection.run(`CREATE TABLE ${table} AS SELECT * FROM read_parquet(${sqlString(file)})`);
        const count = await connection.runAndReadAll(`SELECT COUNT(*) AS c FROM ${table}`);
        console.log(`DuckDB: loaded ${count.getRowObjectsJS()[0].c} rows into ${table} from ${file}`);
    }
    connection.closeSync();
    return instance;
}

function getInstance() {
    if (!instancePromise) {
        instancePromise = load().catch((err) => {
            instancePromise = undefined;
            throw err;
        });
    }
    return instancePromise;
}

const OPERATORS = {
    eq: (field, p) => `${field} = ${p}`,
    any: (field, p) => `list_contains(${p}, ${field})`,
    lower_any: (field, p) => `list_contains(${p}, lower(${field}))`,
    regex: (field, p) => `regexp_matches(${field}, ${p}, 'i')`,
    gte: (field, p) => `${field} >= CAST(${p} AS TIMESTAMPTZ)`,
    lte: (field, p) => `${field} <= CAST(${p} AS TIMESTAMPTZ)`
};

const TYPES = {
    text: VARCHAR,
    date: VARCHAR,
    bool: BOOLEAN,
    textlist: LIST(VARCHAR)
};

function renderWhere(filters) {
    var where = '';
    var params = [];
    filters.forEach((f) => {
        params.push(f);
        where += ` AND ${OPERATORS[f.op](f.field, '$' + params.length)}`;
    });
    return { where, params };
}

function toJs(row) {
    var out = {};
    Object.keys(row).forEach((key) => {
        out[key] = ('bigint' === typeof row[key]) ? Number(row[key]) : row[key];
    });
    return out;
}

async function runQueries(query, countQuery, filters) {
    // one connection per request, so concurrent requests don't block each other
    const connection = await (await getInstance()).connect();
    const values = filters.map((f) => ('textlist' === f.kind ? listValue(f.value) : f.value));
    const types = filters.map((f) => TYPES[f.kind]);

    try {
        var dbres = await connection.runAndReadAll(query, values, types);
        var countRes = await connection.runAndReadAll(countQuery, values, types);
    } finally {
        connection.closeSync();
    }
    const rows = dbres.getRowObjectsJS().map(toJs);

    return {
        total_count: Number(countRes.getRowObjectsJS()[0].total_count),
        row_count: rows.length,
        result: rows
    };
}

async function init() {
    await getInstance();
}

async function close() {
    if (instancePromise) {
        (await instancePromise).closeSync();
        instancePromise = undefined;
    }
}

// DuckDB sorts text by bytes by default ('Ä' after 'Z'). To get the same order as the
// en_US.UTF-8 collation of the Postgres database on Heroku (glibc):
//   - the ICU collation `de` sorts umlauts like their base letter
//   - glibc ignores spaces and punctuation on the first level ('St.Galler' ~ 'StGaller'),
//     so the text without them is compared first
function sortExpression(column, order, isText) {
    if (!isText) {
        return `${column} ${order}`;
    }
    return `regexp_replace(${column}, '[^\\p{L}\\p{N}]', '', 'g') COLLATE de ${order}, ${column} COLLATE de ${order}`;
}

exports.renderWhere = renderWhere;
exports.sortExpression = sortExpression;
exports.runQueries = runQueries;
exports.init = init;
exports.close = close;
