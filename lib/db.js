'use strict';

var Moment = require('moment');
var _ = require('underscore');
var path = require('path');

if (process.env.NODE_ENV) {
    const dotenv_path = path.join(__dirname, `../.env.${process.env.NODE_ENV}`);
    require('dotenv').config({ path: dotenv_path, override: true, quiet: true });
} else {
    require('dotenv').config({ quiet: true });
}

// DB_BACKEND selects the storage: 'postgres' (default, needs DATABASE_URL)
// or 'duckdb' (in-process, loads Parquet files from DATA_DIR)
const backendName = (process.env.DB_BACKEND || 'postgres').toLowerCase();
const backend = loadBackend(backendName);

exports.station = station;
exports.calendar = calendar;
exports.area = area;
exports.dateRanges = dateRanges;
exports.init = () => backend.init();
exports.close = () => backend.close();
exports.backendName = backendName;

// columns that can be used in the `sort` parameter (whitelist to prevent SQL injection)
const COLUMNS = {
    calendar: ['region', 'zip', 'area', 'station', 'waste_type', 'col_date', 'description'],
    station: ['region', 'zip', 'name', 'oil', 'metal', 'glass', 'textile', 'description']
};
const SORT_ALIASES = {
    date: 'col_date',
    type: 'waste_type'
};

function loadBackend(name) {
    if ('duckdb' === name) {
        return require('./db_duckdb');
    }
    if ('postgres' === name) {
        return require('./db_postgres');
    }
    throw new Error(`Unknown DB_BACKEND '${name}', use 'postgres' or 'duckdb'`);
}

/*
 * A filter is a backend independent description of a WHERE condition:
 *   { field, op, kind, value }
 *   op:   'eq' | 'any' | 'regex' | 'gte' | 'lte' | 'lower_any'
 *   kind: 'text' | 'bool' | 'textlist' | 'date'
 * The backend renders it to SQL with its own placeholders/functions.
 */
function buildQuery(table, filters, sort, limit, offset) {
    const { where, params } = backend.renderWhere(filters);

    const query = `SELECT * FROM ${table} WHERE 1 = 1${where} ORDER BY ${sort} LIMIT ${limit} OFFSET ${offset}`;
    const countQuery = `SELECT COUNT(1) AS total_count FROM ${table} WHERE 1 = 1${where}`;

    return { query, countQuery, params };
}

// same behaviour as Postgres: decimals are rounded, negative values are an error
function toInt(value, fallback, name) {
    const num = Math.round(Number(value));
    if (null === value || '' === value || !Number.isFinite(num)) {
        return fallback;
    }
    if (num < 0) {
        throw `${name} must not be negative`;
    }
    return num;
}

// sort entries are [column, direction] pairs, the backend renders them (e.g. with a collation)
const DEFAULT_SORT = {
    calendar: [['col_date', 'desc']],
    station: [['region', 'asc'], ['name', 'asc']]
};
// primary key columns, appended to every sort so that rows with equal sort values
// (e.g. several collections on the same date) always come in the same order (stable paging)
const TIEBREAKER = {
    calendar: [['region', 'asc'], ['area', 'asc'], ['waste_type', 'asc'], ['col_date', 'asc']],
    station: [['region', 'asc'], ['name', 'asc']]
};
const NON_TEXT_COLUMNS = ['col_date', 'oil', 'metal', 'glass', 'textile'];

function renderSort(entries) {
    return entries
        .map(([column, order]) => backend.sortExpression(column, order, !NON_TEXT_COLUMNS.includes(column)))
        .join(', ');
}

async function result(table, params, sort, limit, offset) {
    const filters = parseParams(params);
    const sortEntries = parseSort(table, sort) || DEFAULT_SORT[table];
    const dbSort = renderSort(sortEntries.concat(TIEBREAKER[table]));
    limit = toInt(limit, 500, 'LIMIT');
    offset = toInt(offset, 0, 'OFFSET');

    const { query, countQuery, params: queryParams } = buildQuery(table, filters, dbSort, limit, offset);

    try {
        var dbResult = await backend.runQueries(query, countQuery, queryParams);
    } catch (err) {
        throw `Error while getting data from db: ${err}`;
    }
    return {
        '_metadata': {
            'total_count': dbResult.total_count,
            'row_count': dbResult.row_count
        },
        'result': dbResult.result
    };
}

async function calendar(params, sort, limit, offset) {
    return result('calendar', params, sort, limit, offset);
}

async function station(params, sort, limit, offset) {
    return result('station', params, sort, limit, offset);
}

async function area(params) {
    var filters = [];
    filters = addFilter(filters, params, 'region', 'region', 'eq', 'text');

    const { where, params: queryParams } = backend.renderWhere(filters);
    const query = `SELECT region, area FROM calendar WHERE area <> ''${where}`
        + ' GROUP BY region, area ORDER BY region, area';
    const countQuery = `SELECT COUNT(*) AS total_count FROM (${query}) main_query`;

    try {
        var dbResult = await backend.runQueries(query, countQuery, queryParams);
    } catch (err) {
        throw `Error while getting data from db: ${err}`;
    }
    return {
        '_metadata': {
            'total_count': dbResult.total_count,
            'row_count': dbResult.row_count
        },
        'result': dbResult.result
    };
}

// first and last collection date per region: { region: { first_date, last_date } }
async function dateRanges() {
    const query = 'SELECT region, MIN(col_date) AS first_date, MAX(col_date) AS last_date'
        + ' FROM calendar GROUP BY region';
    const countQuery = 'SELECT 0 AS total_count';
    const dbResult = await backend.runQueries(query, countQuery, []);
    const fmt = (value) => Moment(value).format('YYYY-MM-DD');
    var ranges = {};
    dbResult.result.forEach((row) => {
        ranges[row.region] = { first_date: fmt(row.first_date), last_date: fmt(row.last_date) };
    });
    return ranges;
}

function parseParams(params) {
    if (!params) {
        return [];
    }
    var filters = [];

    filters = setTypeParams(filters, params);
    filters = addFilter(filters, params, 'region', 'region', 'eq', 'text');
    filters = addFilter(filters, params, 'zip', 'zip', 'eq', 'text');
    filters = addFilter(filters, params, 'glass', 'glass', 'eq', 'bool');
    filters = addFilter(filters, params, 'oil', 'oil', 'eq', 'bool');
    filters = addFilter(filters, params, 'metal', 'metal', 'eq', 'bool');
    filters = addFilter(filters, params, 'textile', 'textile', 'eq', 'bool');
    filters = addFilter(filters, params, 'station', 'station', 'regex', 'text');
    filters = addFilter(filters, params, 'name', 'name', 'regex', 'text');
    filters = setDateParams(filters, params);
    filters = setAreaParam(filters, params);

    return filters;
}

function addFilter(filters, params, dbField, field, op, kind) {
    if (undefined !== params[field]) {
        var value = params[field];
        if ('text' === kind) {
            value = String(value);
        }
        filters.push({ field: dbField, op: op, kind: kind, value: value });
    }
    return filters;
}

// entries without area (valid for the whole region) are always returned
function setAreaParam(filters, params) {
    if (undefined !== params['area']) {
        var areas = (params['area'] instanceof Array) ? params['area'] : [params['area']];
        var values = _.flatten(_.map(areas, function(area) {
            return [String(area), String(area).toLowerCase()];
        }));
        filters.push({
            field: 'area',
            op: 'lower_any',
            kind: 'textlist',
            value: _.uniq([''].concat(values))
        });
    }
    return filters;
}

function setTypeParams(filters, params) {
    if (undefined !== params['type']) {
        filters.push({ field: 'waste_type', op: 'eq', kind: 'text', value: String(params['type']) });
    }
    if (undefined !== params['types']) {
        var types = (params['types'] instanceof Array) ? params['types'] : [params['types']];
        filters.push({ field: 'waste_type', op: 'any', kind: 'textlist', value: types.map(String) });
    }
    return filters;
}

function setDateParams(filters, params) {
    if (undefined !== params['start']) {
        let startDate = Moment(params['start']);
        if (startDate.isValid()) {
            filters.push({ field: 'col_date', op: 'gte', kind: 'date', value: startDate.format('YYYY-MM-DD') });
        }
    }
    if (undefined !== params['end']) {
        let endDate = Moment(params['end']);
        if (endDate.isValid()) {
            filters.push({ field: 'col_date', op: 'lte', kind: 'date', value: endDate.format('YYYY-MM-DD') });
        }
    }
    return filters;
}

// Turns e.g. `date:desc,name` into [['col_date', 'desc'], ['name', 'asc']].
// Only whitelisted columns and directions are accepted, everything else throws.
function parseSort(table, sort) {
    if (!sort) {
        return false;
    }
    var dbSort = [];
    _.each(String(sort).split(','), function(entry) {
        var sortParam = entry.trim().split(':');
        var param = sortParam[0].trim();
        param = SORT_ALIASES[param] || param;
        if (!COLUMNS[table].includes(param)) {
            throw `Invalid sort column '${sortParam[0]}'`;
        }
        var order = (sortParam[1] || 'asc').trim().toLowerCase();
        if (!['asc', 'desc'].includes(order)) {
            throw `Invalid sort order '${sortParam[1]}'`;
        }
        dbSort.push([param, order]);
    });

    return dbSort;
}
