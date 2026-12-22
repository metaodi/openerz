/*global describe it*/
'use strict';

var fs = require('fs'),
    path = require('path'),
    should = require('should'),
    yaml = require('js-yaml');

var REGIONS_DIR = path.join(__dirname, '..', 'config', 'regions');
var KARTE_DIR = path.join(__dirname, '..', 'docs', 'assets', 'karte');

describe('Map of the website (docs/assets/karte)', function() {
    it('should know every region by the name of its config', function() {
        var onMap = new Set();
        fs.readdirSync(KARTE_DIR)
            .filter(function(file) { return /^[A-Z]{2}\.json$/.test(file); })
            .forEach(function(file) {
                JSON.parse(fs.readFileSync(path.join(KARTE_DIR, file))).gemeinden
                    .forEach(function(g) { onMap.add(g.region); });
            });
        // merged municipalities (e.g. Greppen) have no shape anymore, only an entry for the search
        JSON.parse(fs.readFileSync(path.join(KARTE_DIR, 'suche.json')))
            .forEach(function(row) { onMap.add(row[2]); });
        var missing = fs.readdirSync(REGIONS_DIR)
            .filter(function(file) { return file.endsWith('.yml'); })
            .filter(function(file) { return yaml.load(fs.readFileSync(path.join(REGIONS_DIR, file), 'utf8')).bfs; })
            .map(function(file) { return file.slice(0, -4); })
            .filter(function(region) { return !onMap.has(region); });
        should(missing).deepEqual([], 'regenerate the map with research/build_karte.py');
    });
});
