var _ = require('underscore');
var Accepts = require('accepts');
var Boom = require('@hapi/boom');

exports.negotiate = negotiate;
exports.select = select;

// find the option (ext/mimetype) requested by the client, either by the format
// in the URL (e.g. `.ics`) or by the Accept header
function select(request, options) {
    var validFormats;
    var format;

    if (request.orig.params.format) {
        // format in the URL
        validFormats = _.pluck(options, 'ext');
        format = request.params.format.slice(1);
    } else {
        // format in Accept header
        var accept = Accepts(request.raw.req);
        validFormats = _.pluck(options, 'mimetype');
        format = accept.types(validFormats);
    }

    var result = _.find(options, function(obj) {
        return (format === obj.ext) || (format === obj.mimetype);
    });
    return { result: result, validFormats: validFormats };
}

// `response` of an option is either the response itself or an (async) function returning it,
// so that only the requested format is generated
async function negotiate(request, h, options) {
    var selected = select(request, options);
    var result = selected.result;

    if (result) {
        var body = _.isFunction(result.response) ? await result.response() : result.response;
        var response = h.response(body);
        response.header('Content-Type', result.mimetype);
        if (result.filename) {
            response.header('Content-Disposition', 'attachment; filename="' + result.filename + '"');
        }
        return response;
    } else {
        throw Boom.notAcceptable('Client must use one of the valid formats: ' + selected.validFormats.join(', '));
    }
}
