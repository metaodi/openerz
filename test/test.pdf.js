/*global describe it*/
'use strict';

var should = require('should'),
    holidays = require('../lib/holidays'),
    pdf = require('../lib/pdf'),
    icons = require('../lib/pdf_icons');

describe('PDF calendar (test.pdf)', function() {
    describe('holidays', function() {
        it('should calculate Easter Sunday', function() {
            holidays.easter(2026).format('YYYY-MM-DD').should.equal('2026-04-05');
            holidays.easter(2027).format('YYYY-MM-DD').should.equal('2027-03-28');
            holidays.easter(2028).format('YYYY-MM-DD').should.equal('2028-04-16');
        });

        it('should return the holidays of the Canton of Zurich by default', function() {
            var result = holidays.holidays(2027, 'thalwil', 'de');
            result['2027-01-02'].should.equal('Berchtoldstag');
            result['2027-03-26'].should.equal('Karfreitag');
            result['2027-05-06'].should.equal('Auffahrt');
            result['2027-05-17'].should.equal('Pfingstmontag');
            result['2027-08-01'].should.equal('Nationalfeiertag');
            should(result['2027-11-01']).be.undefined();
        });

        it('should use the holidays of the canton of the region', function() {
            var result = holidays.holidays(2027, 'stgallen', 'en');
            result['2027-11-01'].should.equal('All Saints\' Day');
            should(result['2027-05-01']).be.undefined();
        });

        it('should use the holidays of the region config instead of the canton', function() {
            var seon = holidays.holidays(2027, 'seon', 'de');
            seon['2027-01-02'].should.equal('Berchtoldstag');
            should(seon['2027-05-27']).be.undefined();  // Fronleichnam
            should(seon['2027-11-01']).be.undefined();  // Allerheiligen
            holidays.holidays(2027, 'wettingen', 'de')['2027-05-27'].should.equal('Fronleichnam');
        });

        it('should take the canton from the config of the region', function() {
            holidays.canton('luzern').should.equal('LU');
            holidays.canton('unknown').should.equal('ZH');
            var result = holidays.holidays(2027, 'luzern', 'de');
            result['2027-12-08'].should.equal('Mariä Empfängnis');
            should(result['2027-05-01']).be.undefined();
        });
    });

    describe('years', function() {
        it('should cover all years with entries', function() {
            var docs = [{ col_date: '2026-12-30' }, { col_date: '2028-01-04' }];
            pdf.years(docs, {}).should.deepEqual([2026, 2027, 2028]);
        });

        it('should use start/end if there are no entries', function() {
            pdf.years([], { start: '2030-01-01', end: '2030-06-30' }).should.deepEqual([2030]);
        });
    });

    describe('region name', function() {
        it('should use the name of the region config', function() {
            pdf.regionName('langnau').should.equal('Langnau a. A.');
            pdf.regionName('stgallen').should.equal('St. Gallen');
            pdf.regionName('unknown-town').should.equal('Unknown-town');
            pdf.regionName('').should.equal('OpenERZ');
        });
    });

    describe('file name', function() {
        it('should contain region, area and year', function() {
            var docs = [{ col_date: '2027-01-05' }];
            pdf.fileName(docs, { region: 'thalwil', area: 'A' }).should.equal('openerz-thalwil-a-2027.pdf');
            pdf.fileName([], { region: 'basel', start: '2030-01-01', end: '2030-12-31' }).should.equal('openerz-basel-2030.pdf');
        });

        it('should contain the first and last year of several years', function() {
            var docs = [{ col_date: '2026-12-29' }, { col_date: '2027-01-05' }];
            pdf.fileName(docs, { region: 'basel' }).should.equal('openerz-basel-2026-2027.pdf');
        });
    });

    describe('areas', function() {
        it('should accept a single area or a list', function() {
            pdf.areas({ area: 'A' }).should.deepEqual(['a']);
            pdf.areas({ area: ['2', 'Oekibus-Dienstag', '2'] }).should.deepEqual(['2', 'oekibus-dienstag']);
            pdf.areas({}).should.deepEqual([]);
        });

        it('should use all areas in the file name', function() {
            pdf.fileName([{ col_date: '2027-01-05' }], { region: 'duebendorf', area: ['2', 'oekibus-dienstag'] })
                .should.equal('openerz-duebendorf-2-oekibus-dienstag-2027.pdf');
        });

        it('should keep one column per area for up to two areas', function() {
            var docs = [
                { col_date: '2027-01-05', waste_type: 'waste', area: '2' },
                { col_date: '2027-01-05', waste_type: 'oekibus', area: 'oekibus-dienstag' }
            ];
            pdf.areaGroups(docs, ['2', 'oekibus-dienstag']).should.deepEqual([['2'], ['oekibus-dienstag']]);
            pdf.areaGroups(docs, ['2']).should.deepEqual([['2']]);
            pdf.areaGroups(docs, []).should.deepEqual([]);
        });

        it('should group more areas without a common waste type into one column', function() {
            var docs = [
                { col_date: '2027-01-04', waste_type: 'waste', area: 'kehr mo' },
                { col_date: '2027-01-04', waste_type: 'bulky_goods', area: 'kehr mo' },
                { col_date: '2027-01-14', waste_type: 'cardboard', area: 'kar 2' },
                { col_date: '2027-01-15', waste_type: 'paper', area: 'pap 2' },
                { col_date: '2027-01-06', waste_type: 'organic', area: '' }
            ];
            pdf.areaGroups(docs, ['kehr mo', 'kar 2', 'pap 2']).should.deepEqual([['kehr mo', 'kar 2', 'pap 2']]);
        });

        it('should need more columns for areas with a common waste type', function() {
            var docs = [
                { col_date: '2027-01-04', waste_type: 'waste', area: 'kehr mo' },
                { col_date: '2027-01-05', waste_type: 'waste', area: 'kehr di' },
                { col_date: '2027-01-08', waste_type: 'waste', area: 'kehr fr' },
                { col_date: '2027-01-14', waste_type: 'cardboard', area: 'kar 2' }
            ];
            pdf.areaGroups(docs, ['kehr mo', 'kar 2', 'kehr di']).should.deepEqual([['kehr mo', 'kar 2'], ['kehr di']]);
            pdf.areaGroups(docs, ['kehr mo', 'kehr di', 'kehr fr']).length.should.equal(3);
        });

        it('should render a PDF with three areas in one column', async function() {
            var docs = [
                { col_date: '2027-01-04', waste_type: 'waste', area: 'kehr mo' },
                { col_date: '2027-01-14', waste_type: 'cardboard', area: 'kar 2' },
                { col_date: '2027-01-15', waste_type: 'paper', area: 'pap 2' }
            ];
            var buffer = await pdf.convertToPdf(docs, { region: 'solothurn', area: ['kehr mo', 'kar 2', 'pap 2'], lang: 'de' });
            buffer.slice(0, 5).toString().should.equal('%PDF-');
        });

        it('should render a PDF with two areas', async function() {
            var docs = [
                { col_date: '2027-01-05', waste_type: 'waste', area: '2' },
                { col_date: '2027-01-05', waste_type: 'oekibus', area: 'oekibus-dienstag', description: 'line 1\nline 2' },
                { col_date: '2027-01-06', waste_type: 'special', area: '' }
            ];
            var buffer = await pdf.convertToPdf(docs, { region: 'duebendorf', area: ['2', 'oekibus-dienstag'], lang: 'de' });
            buffer.slice(0, 5).toString().should.equal('%PDF-');
        });
    });

    describe('icons', function() {
        it('should provide an icon for every waste type', function() {
            var wasteTypes = Object.keys(require('../lib/config').wastetypes());
            wasteTypes.forEach(function(type) {
                icons.TYPE_ORDER.should.containEql(type);
            });
        });
    });

    describe('convertToPdf', function() {
        it('should render a PDF', async function() {
            var docs = [
                { col_date: '2027-01-04', waste_type: 'waste' },
                { col_date: '2027-01-04', waste_type: 'paper', station: 'Bahnhof' },
                { col_date: '2027-07-01', waste_type: 'unknown_type' }
            ];
            var buffer = await pdf.convertToPdf(docs, { region: 'thalwil', area: 'a', lang: 'de' });
            buffer.slice(0, 5).toString().should.equal('%PDF-');
        });
    });
});
