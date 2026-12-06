'use strict';

var liftOff = require('./lib/server').liftOff;
var db = require('./lib/db');

const formatLogEvent = function(event) {
    console.log(`[${event.tags}], ${event.data}`);
};


(async () => {
    try {
        // load the data before accepting requests (fails early if data is missing)
        await db.init();
        console.log(`Using DB backend: ${db.backendName}`);

        var server = await liftOff();
        await server.start();
        console.log(`Server started at ${server.info.uri}`);
        server.events.on('log', formatLogEvent);

    } catch (err) {
        console.log('Got an error while starting server: ' + err);
        throw err;
    }
})();
