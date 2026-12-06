'use strict';

// Load the config.yml in a global variable
var config = require('./config'),
    appConfig = config.app(),
    version = config.version();

var Hapi = require('@hapi/hapi');
var HapiSwagger = require('hapi-swagger');
var Inert = require('@hapi/inert');
var Vision = require('@hapi/vision');
var H2o2 = require('@hapi/h2o2');

var route = require('./route');

var currentYear = new Date().getFullYear();

var swaggerOptions = {
    OAS: 'v3.0',
    basePath: appConfig.basepath,
    grouping: 'tags',
    tryItOutEnabled: true,
    debug: false,
    info: {
        title: 'Open ERZ API',
        version: version,
        description: '<ul style=\'list-style-type: disc; padding: 20px; font-size: 16px;\'><li>This API currently provides data from Zürich, Thalwil, Basel, St. Gallen, Uster and some more municipalities in the Canton of Zurich.</<li><li>The data is provided on the <a href=\'https://data.stadt-zuerich.ch/\'>open data portal of the City of Zurich</a></li><li>All the code <a href=\'https://github.com/metaodi/openerz\'>is open source and can be found on GitHub</a></li><li>All notable changes to this API are documented in <a href=\'https://github.com/metaodi/openerz/blob/master/CHANGELOG.md\'>it\'s CHANGELOG</a>.</li><li>The logo was created by sigit milshtein from the Noun Project (CC-BY 3.0)</li></ul>',
        license: {
            name: 'MIT License',
            url: 'https://github.com/metaodi/openerz/blob/master/LICENSE.md'
        },
        contact: {
            name: '© Stefan Oderbolz ' + currentYear,
            url: 'https://github.com/metaodi/openerz',
            email: 'openerz@metaodi.ch'
        }
    }
};

const liftOff = async function () {  
    // create new server
    const server = new Hapi.Server({
        port: appConfig.port,
        routes: {
            // allow browser apps on other origins (e.g. the explainer web app on GitHub Pages)
            // to read the public data
            cors: {
                origin: ['*'],
                credentials: false
            }
        }
    });
    await server.register([
        { plugin: HapiSwagger, options: swaggerOptions },
        Inert,
        Vision,
        H2o2,
        route
    ]);
    return server;
};

exports.liftOff = liftOff;
