/*global describe it before after*/
'use strict';

var should = require('should'),
    liftOff = require('../lib/server').liftOff;

var server;

describe('make sure the server is running (test.server)', function() {
    before(async function() {
        server = await liftOff();
        await server.initialize();
        console.log('Server initialized');
    });

    after(async function() {
        await server.stop();
        console.log('Server stopped.');
    });

    describe('Isalive is working', function() {
        it('should return is up and running!', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/isalive'
            });
            response.payload.should.equal('Is up and running!');
        });
    });

    describe('API doc is working', function() {
        it('should return the docs.', async function() {
            var response = await server.inject({
                method: 'GET',
                url: 'http://localhost:8080/documentation'
            });
            response.statusCode.should.equal(200);
            response.payload.should.match(/.*Open ERZ API.*/);
        });
    });

    describe('OpenAPI spec is working', function() {
        it('should return an OpenAPI 3.0 spec.', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/openapi.json'
            });
            response.statusCode.should.equal(200);
            response.result.openapi.should.match(/^3\.0/);
            response.result.info.title.should.equal('Open ERZ API');
        });

        it('should redirect the old swagger.json to openapi.json.', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/swagger.json'
            });
            response.statusCode.should.equal(301);
            response.headers.location.should.equal('/openapi.json');
        });
    });

    describe('Catch-all redirect is working', function() {
        it('should redirect to the api docs.', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/xyz'
            });
            response.statusCode.should.equal(302);
            response.headers.location.should.match(/.*\/documentation$/);
        });

        ['api.openerz.ch', 'openerz.metaodi.ch'].forEach(function(host) {
            it('should stay on the same host and protocol for ' + host, async function() {
                var response = await server.inject({
                    method: 'GET',
                    url: '/',
                    headers: { host: host }
                });
                response.statusCode.should.equal(302);
                response.headers.location.should.equal('/documentation');
            });
        });
    });
});
