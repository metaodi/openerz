'use strict';

var _ = require('underscore');
var Boom = require('@hapi/boom');
var content = require('./content');
var db = require('./db');
var format = require('./format');
var pdf = require('./pdf');

exports.handler = calendarHandler;

// default number of returned entries if the `limit` parameter is missing:
// a subscribed ICS calendar must contain all entries (otherwise the latest dates are cut off),
// JSON is meant to be paginated, the PDF shows whole years
var DEFAULT_LIMIT = { json: 500, ics: 10000, pdf: 10000 };
var FORMATS = [
    { ext: 'json', mimetype: 'application/json' },
    { ext: 'ics', mimetype: 'text/calendar' },
    { ext: 'pdf', mimetype: 'application/pdf' }
];

function getLimit(request) {
    if (request.query.limit !== undefined) {
        return request.query.limit;
    }
    var selected = content.select(request, FORMATS).result;
    return selected ? DEFAULT_LIMIT[selected.ext] : DEFAULT_LIMIT.json;
}

function isPdfRequest(request) {
    var selected = content.select(request, FORMATS).result || {};
    return selected.ext === 'pdf';
}

// a printed calendar only makes sense for one region
function checkPdfRequest(request) {
    if (isPdfRequest(request) && !request.query.region) {
        throw Boom.badRequest('The PDF format requires the `region` parameter');
    }
}

// the PDF has room for two areas; more areas are only possible if they share columns (see pdf.areaGroups)
function checkPdfAreas(request, docs) {
    if (isPdfRequest(request) && pdf.areaGroups(docs.result, pdf.areas(request.query)).length > pdf.MAX_AREAS) {
        throw Boom.badRequest('The PDF format supports at most ' + pdf.MAX_AREAS + ' areas ' +
            '(areas without a common waste type count as one, e.g. separate tours for waste, cardboard and paper)');
    }
}

function pdfOptions(query, lang) {
    return _.extend(_.pick(query, 'region', 'area', 'zip', 'start', 'end'), { lang: lang });
}

// the possible responses, only the requested one is generated
function responses(docs, params, query, lang) {
    return [
        {
            ext: 'json',
            mimetype: 'application/json',
            response: () => format.calendarEntry(docs)
        },
        {
            ext: 'ics',
            mimetype: 'text/calendar',
            response: () => format.convertToIcal(docs.result, lang, query.reminder)
        },
        {
            ext: 'pdf',
            mimetype: 'application/pdf',
            filename: pdf.fileName(docs.result, params),
            response: () => pdf.convertToPdf(docs.result, pdfOptions(query, lang))
        }
    ];
}

function calendarHandler(type) {
    var getParams = function(query) {
        var params = _.omit(query, [ 'sort', 'limit', 'offset', 'lang', 'reminder' ]);
        if (type) {
            params['type'] = type;
        }

        return params;
    };
    return async function(request, h) {
        var params = getParams(request.query);

        var lang = request.query.lang || 'en';
        checkPdfRequest(request);

        var docs;
        try {
            docs = await db.calendar(params, request.query.sort, getLimit(request), request.query.offset);
        } catch (err) {
            console.log('error', err);
            throw Boom.badRequest('Invalid request: ' + err);
        }
        checkPdfAreas(request, docs);
        try {
            return await content.negotiate(request, h, responses(docs, params, request.query, lang));
        } catch (err) {
            console.log('error', err);
            throw Boom.badRequest('Invalid request: ' + err);
        }
    };
}
