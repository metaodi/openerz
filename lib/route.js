'use strict';

var _ = require('underscore');
var Joi = require('joi');
var calendar = require('./calendar');
var station = require('./station');
var area = require('./area');
var config = require('./config');
var db = require('./db');

exports.plugin = {
    name: 'OpenERZ Routing',
    version: config.version(),
    multiple: false,
    once: true,
    register: async (server, options) => {
        await generateRoutes(server);
    }
};

// eslint-disable-next-line max-lines-per-function, complexity
async function generateRoutes(server) {
    /* Add static routes */
    try {
        addStaticRoutes(server);
    } catch(err) {
        console.error('Error while adding static routes');
        throw err;
    }

    /* Add routes needed for the API docs */
    try {
        addApiDocRoutes(server);
    } catch(err) {
        console.error('Error while adding api docs routes');
        throw err;
    }

    /* Add a route for the collection stations */
    try {
        addStationRoutes(server);
    } catch(err) {
        console.error('Error while adding station routes');
        throw err;
    }

    /* Add a route for the regions and their metadata */
    try {
        addRegionRoutes(server);
    } catch(err) {
        console.error('Error while adding region routes');
        throw err;
    }

    /* Add routes for the calendars */
    try {
        addCalendarRoutes(server);
    } catch(err) {
        console.error('Error while adding calendar routes');
        throw err;
    }

    /* Add routes for the params */
    try {
        addParamRoutes(server);
    } catch(err) {
        console.error('Error while adding parameter routes');
        throw err;
    }
}

function addStaticRoutes(server) {
    /* Server everything in the 'public' directory at /static/ */
    server.route({
        method: 'GET',
        path: '/static/{param*}',
        handler: {
            directory: {
                path: 'public',
                index: true,
                redirectToSlash: true
            }
        }
    });

    server.route({
        method: 'GET',
        path: '/favicon.ico',
        handler: {
            file: 'public/favicon.ico'
        }
    });

    /* Status route for monitoring */
    server.route({
        method: 'GET',
        path: '/isalive',
        handler: (request, h) => 'Is up and running!'
    });
}

function addApiDocRoutes(server) {
    /* catch all route to serve api docs */
    var apiDocsRoutes = [
        '/{path*}',
        '/doc',
        '/api',
    ];
    _.each(apiDocsRoutes, function(path) {
        server.route({
            method: 'GET',
            path: path,
            handler: redirectToDocs()
        });
    });

    /* keep the old Swagger 2.0 URL working, the spec is now served as OpenAPI 3.0 */
    server.route({
        method: 'GET',
        path: '/swagger.json',
        handler: (request, h) => h.redirect('/openapi.json').permanent()
    });
}

function redirectToDocs() {
    return function(request, h) {
        var protocol = 'http';

        var host = request.headers.host;
        if ('openerz.metaodi.ch' === host) {
            protocol = 'https';
        } 
        return h.redirect(protocol + '://' + host + '/documentation');
    };
}

// Models
const stationItem = Joi.object({
    zip: Joi.number(),
    name: Joi.string(),
    kind: Joi.object({
        oil: Joi.boolean(),
        metal: Joi.boolean(),
        glass: Joi.boolean(),
        textile: Joi.boolean()
    }).label('Waste types at this station'),
    region: Joi.string(),
    description: Joi.string()
}).label('Station entry');

const stationModel = Joi.object({
    _metadata: Joi.object({
        total_count: Joi.number(),
        row_count: Joi.number()
    }).label('Metadata of the response'),
    result: Joi.array().items(stationItem).label('List of station entries')
}).label('Station result');

const calendarItem = Joi.object({
    date: Joi.string(),
    waste_type: Joi.string(),
    zip: Joi.number().allow(''),
    area: Joi.string().allow(''),
    station: Joi.string().allow(null),
    region: Joi.string(),
    description: Joi.string(),
}).label('Calendar entry');

const areaItem = Joi.object({
    region: Joi.string(),
    area: Joi.string()
}).label('Area entry');

const calendarModel = Joi.object({
    _metadata: Joi.object({
        total_count: Joi.number(),
        row_count: Joi.number()
    }).label('Metadata of the response'),
    result: Joi.array().items(calendarItem).label('List of calendar entries')
}).label('Calendar result');

const parameterModel = Joi.object({
    _metadata: Joi.object({
        total_count: Joi.number(),
        row_count: Joi.number()
    }).label('Metadata of the response'),
    result: Joi.array().items(Joi.string()).label('List of parameter entries')
}).label('Parameter result');

const regionModel = Joi.object({
    _metadata: Joi.object({
        total_count: Joi.number(),
        row_count: Joi.number()
    }).label('Metadata of the response'),
    result: Joi.array().items(Joi.object({
        region: Joi.string().description('Value of the `region` parameter'),
        name: Joi.string().description('Display name, e.g. `Langnau a. A.`'),
        canton: Joi.string().description('Abbreviation of the canton, e.g. `ZH`'),
        bfs: Joi.number().description('BFS number of the municipality'),
        zip: Joi.number().description('Zip code of the region (if it has only one)'),
        area_label: Joi.string().description('Short description of the areas, e.g. `Zone A–D`'),
        area_type: Joi.string().description('`street` or `zip` if the areas are streets or zip codes'),
        places: Joi.array().items(Joi.string()).description('Villages of the municipality'),
        holidays: Joi.array().items(Joi.string()).description('Holidays of the region, if they differ from the canton'),
        types: Joi.array().items(Joi.string()).description('Waste types of the region'),
        first_date: Joi.string().description('Date of the first collection in the calendar (YYYY-MM-DD)'),
        last_date: Joi.string().description('Date of the last collection in the calendar (YYYY-MM-DD)')
    }).label('Region')).label('List of regions')
}).label('Region result');

const areaModel = Joi.object({
    _metadata: Joi.object({
        total_count: Joi.number(),
        row_count: Joi.number()
    }).label('Metadata of the response'),
    result: Joi.array().items(areaItem).label('List of area entries')
}).label('Area result');

const errorModel = Joi.object({
    statusCode: Joi.number().label('HTTP Status Code'),
    error: Joi.string().label('Type of error'),
    message: Joi.string().label('Error message')
}).label('Error');

// adds the first and last collection date from the database to the regions, cached for an hour
var dateRangeCache = { list: null, time: 0 };
async function withDateRanges(list) {
    if (dateRangeCache.list && Date.now() - dateRangeCache.time < 3600 * 1000) {
        return dateRangeCache.list;
    }
    try {
        var ranges = await db.dateRanges();
    } catch (err) {
        console.error(`Could not load the date ranges of the regions: ${err}`);
        return list;
    }
    dateRangeCache = {
        list: _.map(list, (r) => _.extend({}, r, ranges[r.region] || {})),
        time: Date.now()
    };
    return dateRangeCache.list;
}

function addRegionRoutes(server) {
    var regions = config.region();
    var list = _.map(_.keys(regions).sort(), function(key) {
        return _.extend({}, regions[key].meta, { types: regions[key].types });
    });
    server.route({
        method: 'GET',
        path: '/api/regions{format?}',
        config: {
            description: 'Get regions',
            notes: 'Returns all regions with their metadata (name, canton, BFS number, description of the areas)'
                + ' and the dates of the first and last collection in the calendar.',
            tags: [ 'api', 'parameter' ],
            plugins: {
                'hapi-swagger': {
                    responses: {
                        200: { schema: regionModel },
                        400: { schema: errorModel}
                    }
                }
            },
            validate: {
                params: Joi.object({
                    format: Joi.string().allow('', '.json').default('.json')
                        .description('The format in which the ressource should be returned, only `json` is supported')
                })
            }
        },
        handler: async function () {
            var result = await withDateRanges(list);
            return { '_metadata': { 'total_count': result.length, 'row_count': result.length }, 'result': result };
        }
    });
}

// eslint-disable-next-line max-lines-per-function
function addStationRoutes(server) {
    var regions = _.keys(config.region()).sort();
    server.route({
        method: 'GET',
        path: '/api/stations{format?}',
        config: {
            description: 'Get stations',
            notes: 'Return all waste collection stations (Sammelstellen)',
            tags: [ 'api', 'station' ],
            plugins: {
                'hapi-swagger': {
                    responses: {
                        200: { schema: stationModel },
                        400: { schema: errorModel}
                    }
                }
            },
            validate: {
                /* eslint-disable max-len */
                params: Joi.object({
                    format: Joi.string().allow('', '.json').description('The format in which the ressource should be returned, only `json` is supported').default('.json')
                }),
                query: Joi.object({
                    region: Joi.string().valid(...regions).description('The region of the station'),
                    zip: Joi.number().integer().min(1000).max(9999).description('The zip code of the station (not all regions provide zip codes)'),
                    name: Joi.string().description('Case insensitive search for the station name, supports regex'),
                    glass: Joi.boolean().description('Whether the station provides glass container or not'),
                    oil: Joi.boolean().description('Whether the station provides an oil container or not'),
                    metal: Joi.boolean().description('Whether the station provides a metal container or not'),
                    textile: Joi.boolean().description('Whether the station provides a textile container or not'),
                    sort: Joi.string().optional().description('Sort order for result, e.g. `zip` or `name:desc`. Multiple values can be comma-separated.'),
                    offset: Joi.number().optional().description('Offset from all results, together with `limit` this can be used for pagination.').default(0),
                    limit: Joi.number().optional().description('Limit the amount of returned records.').default(500)
                })
                /* eslint-enable max-len */
            }
        },
        handler: station.handler()
    });
}

function addCalendarRoutes(server) {
    var params = config.parameter();
    _.each(config.calendar(), function(routeEntry) {
        server.route({
            method: 'GET',
            path: '/api/calendar' + (routeEntry.type ? '/' + routeEntry.type : '') + '{format?}',
            config: {
                description: routeEntry.description,
                notes: routeEntry.notes,
                tags: [ 'api', 'calendar' ],
                plugins: {
                    'hapi-swagger': {
                        responses: {
                            200: { schema: calendarModel },
                            400: { schema: errorModel}
                        }
                    }
                },
                validate: {
                    /* eslint-disable max-len */
                    params: Joi.object({
                        format: Joi.string().allow('', '.ics', '.json', '.pdf').description('The format of the returned ressource: `json`, `ics` (iCalendar) or `pdf` (printable calendar, A4 landscape, requires the `region` parameter)').default('.json')
                    }),
                    query: Joi.object(_.pick(params, routeEntry.params))
                    /* eslint-enable max-len */
                }
            },
            handler: calendar.handler(routeEntry.type),
        });
    });
}

// eslint-disable-next-line max-lines-per-function
function addParamRoutes(server) {
    var params = config.parameter();
    var regions = config.region();
    var regionList = _.keys(regions).sort();
    server.route({
        method: 'GET',
        path: '/api/parameter/regions',
        config: {
            description: 'Values for the `region` parameter',
            notes: 'Returns a list of string values for the `region` parameter of the calendar endpoint.',
            tags: [ 'api', 'parameter' ],
            plugins: {
                'hapi-swagger': {
                    responses: {
                        200: { schema: parameterModel },
                        400: { schema: errorModel}
                    }
                }
            }
        },
        handler: function (request, h) {
            var result = {
                '_metadata': {
                    'total_count': regionList.length,
                    'row_count': regionList.length
                },
                'result': regionList
            };
            return result;
        }
    });

    var allTypes = config.types();
    server.route({
        /* eslint-disable max-len */
        method: 'GET',
        path: '/api/parameter/types',
        config: {
            description: 'Values for the `types` parameter',
            notes: 'Returns a list of string values for the `types` parameter (by region if the `region` query parameter is given).',
            tags: [ 'api', 'parameter' ],
            plugins: {
                'hapi-swagger': {
                    responses: {
                        200: { schema: parameterModel },
                        400: { schema: errorModel}
                    }
                }
            },
            validate: {
                query: Joi.object(_.pick(params, ['region']))
            }
        },
        handler: function (request, h) {
            var region = request.query.region;
            var docs;
            if (region) {
                docs = regions[region]['types'];
            } else {
                docs = allTypes;
            }
            var result = {
                '_metadata': {
                    'total_count': docs.length,
                    'row_count': docs.length
                },
                'result': docs
            };
            return result;
        }
        /* eslint-enable max-len */
    });


    server.route({
        /* eslint-disable max-len */
        method: 'GET',
        path: '/api/parameter/areas',
        config: {
            description: 'Values for the `area` parameter',
            notes: 'Returns a list of string values for the `area` parameter (by region if the `region` query parameter is given).',
            tags: [ 'api', 'parameter' ],
            plugins: {
                'hapi-swagger': {
                    responses: {
                        200: { schema: areaModel },
                        400: { schema: errorModel}
                    }
                }
            },
            validate: {
                query: Joi.object(_.pick(params, ['region']))
            }
        },
        handler: area.handler()
        /* eslint-enable max-len */
    });
}
