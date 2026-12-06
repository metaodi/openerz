'use strict';

const { Pool } = require('pg');

var pool;

function getPool() {
    if (pool) {
        return pool;
    }
    var ssl = { rejectUnauthorized: false };
    if ('DATABASE_URL' in process.env && process.env.DATABASE_URL.includes('localhost')) {
        ssl = false;
    }
    pool = new Pool({
        connectionString: process.env.DATABASE_URL,
        ssl: ssl
    });

    // the pool with emit an error on behalf of any idle clients
    // it contains if a backend error or network partition happens
    pool.on('error', (err) => {
        console.error('Unexpected error on idle client', err);
        process.exit(-1);
    });
    return pool;
}

const OPERATORS = {
    eq: (field, p) => `${field} = ${p}`,
    any: (field, p) => `${field} = any(${p})`,
    lower_any: (field, p) => `lower(${field}) = any(${p})`,
    regex: (field, p) => `${field} ~* ${p}`,
    gte: (field, p) => `${field} >= ${p}`,
    lte: (field, p) => `${field} <= ${p}`
};

function renderWhere(filters) {
    var where = '';
    var params = [];
    filters.forEach((f) => {
        params.push(f.value);
        where += ` AND ${OPERATORS[f.op](f.field, '$' + params.length)}`;
    });
    return { where, params };
}

async function runQueries(query, countQuery, params) {
    var client;
    try {
        client = await getPool().connect();
        const dbres = await client.query(query, params);
        const countRes = await client.query(countQuery, params);
        return {
            total_count: parseInt(countRes.rows[0]['total_count'], 10),
            row_count: dbres.rowCount,
            result: dbres.rows
        };
    } catch (err) {
        console.error(err.stack);
        throw err;
    } finally {
        if (client) {
            client.release();
        }
    }
}

async function init() {
    getPool();
}

async function close() {
    if (pool) {
        await pool.end();
        pool = undefined;
    }
}

// Postgres sorts text with the collation of the database (e.g. en_US.UTF-8 on Heroku)
function sortExpression(column, order) {
    return `${column} ${order}`;
}

exports.renderWhere = renderWhere;
exports.sortExpression = sortExpression;
exports.runQueries = runQueries;
exports.init = init;
exports.close = close;
