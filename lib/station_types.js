'use strict';

/*
 * Waste types of the collection stations (Sammelstellen), one boolean column per type in station.parquet.
 *
 * ALWAYS: known for every station (true/false).
 * OPTIONAL: null means unknown, i.e. the source was not checked for this type (not «not accepted»).
 * `metal` is the umbrella term of `cans` and `scrap_metal`: it is true if one of them is true.
 */
const ALWAYS = {
    oil: 'an oil container',
    metal: 'a metal container (cans or scrap metal)',
    glass: 'a glass container',
    textile: 'a textile container'
};
const OPTIONAL = {
    cans: 'a container for cans and small household metal (aluminium, tinplate)',
    scrap_metal: 'a scrap metal collection',
    paper: 'a paper collection',
    cardboard: 'a cardboard collection',
    organic: 'an organic waste collection (garden waste, compost)',
    pet: 'a collection of PET bottles',
    batteries: 'a battery collection',
    plastic: 'a plastic collection'
};

exports.DESCRIPTIONS = { ...ALWAYS, ...OPTIONAL };
exports.ALWAYS = Object.keys(ALWAYS);
exports.OPTIONAL = Object.keys(OPTIONAL);
exports.STATION_TYPES = Object.keys(exports.DESCRIPTIONS);
