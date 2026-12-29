var _ = require('underscore');
var Moment = require('moment');
var Fanci = require('fanci');
var Calendar = require('icalendar');
var config = require('./config');
var STATION_TYPES = require('./station_types').STATION_TYPES;
var trans = require('./translate').trans;

exports.calendarEntry = calendarEntry;
exports.stationEntry = stationEntry;
exports.convertToIcal = convertToIcal;

function dateFormat(value) {
    if (value) {
        var dateObj = Moment(value);
        return dateObj.format('YYYY-MM-DD');
    }
    return value;
}

function lowercase(value) {
    if (value) {
        return value.toLowerCase();
    }
    return '';
}

function integer(value) {
    if (value) {
        return parseInt(value);
    }
    return '';
}

function calendarEntry(docs) {
    return {
        '_metadata': docs['_metadata'],
        'result': _.map(docs.result, function(entry) {
            var template = {
                'date': [ 'col_date', dateFormat ],
                'waste_type': 'waste_type',
                'zip': ['zip', integer],
                'area': ['area', lowercase],
                'station': 'station',
                'region': 'region',
                'description': 'description'
            };
            return Fanci.transform(entry, template);
        })
    };
}

function stationEntry(docs) {
    return {
        '_metadata': docs['_metadata'],
        'result': _.map(docs.result, function(entry) {
            var template = {
                'zip': ['zip', integer],
                'name': 'name',
                'kind': _.object(STATION_TYPES, STATION_TYPES),
                'region': 'region',
                'description': 'description'
            };
            return Fanci.transform(entry, template);
        })
    };
}

function addReminder(vEvent, hours) {
    var alarm = vEvent.addComponent('VALARM');
    alarm.addProperty('ACTION', 'DISPLAY');
    alarm.addProperty('TRIGGER', -hours * 3600);
    alarm.addProperty('DESCRIPTION', vEvent.getPropertyValue('SUMMARY'));
}

// eslint-disable-next-line max-lines-per-function
function convertToIcal(docs, lang, reminderHours) {
    trans.setLocale(lang);
    var iCal = initializeCalendar();
    var calInfo = config.wastetypes();
    var vEvent, momDate, info;
    // eslint-disable-next-line complexity
    _.each(docs, function(doc) {
        info = wasteTypeInfo(calInfo, doc.waste_type);
        vEvent = iCal.addComponent('VEVENT');
        if (doc.area && doc.area === doc.zip) {
            vEvent.setSummary(
                trans.translate(info.name) + ', ' + trans.translate('ZIP: $[1]', doc.zip)
            );
        } else if (doc.area) {
            vEvent.setSummary(
                trans.translate(info.name) + ', ' + trans.translate('Area: $[1]', doc.area)
            );
        } else {
            vEvent.setSummary(trans.translate(info.name));
        }

        if (doc.station && doc.waste_type.indexOf('tram') >= 0) {
            vEvent.setLocation(trans.translate('Tram stop') + ': ' + doc.station);
        } else if (doc.station) {
            vEvent.setLocation(trans.translate('Station') + ': ' + doc.station);
        } else if (doc.area && doc.area !== doc.zip) {
            vEvent.setLocation(trans.translate('Area: $[1],', doc.area));
        } else {
            vEvent.setLocation(trans.translate('ZIP: $[1]', doc.zip));
        }

        vEvent.setDescription(trans.translate(doc.description || info.description));

        momDate = Moment(doc['col_date']);
        vEvent.addProperty('DTSTART', momDate.toDate(), { VALUE: 'DATE' });
        vEvent.addProperty('DTEND', momDate.clone().add(1, 'days').toDate(), { VALUE: 'DATE' });

        if (reminderHours) {
            addReminder(vEvent, reminderHours);
        }
    });

    return iCal.toString();
}

// fallback for waste types missing in waste_types.yml (e.g. legacy types)
function wasteTypeInfo(calInfo, type) {
    return calInfo[type] || { name: type, description: type };
}

function initializeCalendar() {
    var iCal = new Calendar.iCalendar(true);
    iCal.addProperty('VERSION', '2.0');
    iCal.addProperty('PRODID', '-//metaodi//openerz//EN');
    iCal.addProperty('NAME', 'OpenERZ');
    iCal.addProperty('X-WR-CALNAME', 'OpenERZ');
    iCal.addProperty('DESCRIPTION', trans.translate('Waste collection calendar'));
    iCal.addProperty('X-WR-CALDESC', trans.translate('Waste collection calendar'));
    iCal.addProperty('TIMEZONE-ID', 'Europe/Zurich');
    iCal.addProperty('TZID', 'Europe/Zurich');
    iCal.addProperty('X-WR-TIMEZONE', 'Europe/Zurich');
    return iCal;
}
