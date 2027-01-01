/*global describe it before after*/
// jscs:disable maximumLineLength
'use strict';

var should = require('should'),
    liftOff = require('../lib/server').liftOff;

var server;

// station types with unknown value (null)
const UNKNOWN_KINDS = {
    cans: null, scrap_metal: null, paper: null, cardboard: null, organic: null, pet: null, batteries: null, plastic: null
};

describe('make sure the server is running (test.api)', function() {
    before(async function() {
        server = await liftOff();
        await server.initialize();
        console.log('Server initialized');
    });

    describe('CORS headers', function() {
        it('should allow requests from other origins', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/regions',
                headers: { origin: 'https://metaodi.ch' }
            });
            response.statusCode.should.equal(200);
            should(response.headers['access-control-allow-origin']).equal('https://metaodi.ch');
        });
    });

    describe('/api/stations is working', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations'
            });
            response.statusCode.should.equal(200);
        });
    });

    describe('/api/stations API with region parameter', function() {
        it('should return entry for zurich', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=zurich'
            });
            response.statusCode.should.equal(200);
            response.result.result[0].should.deepEqual({
                zip: 8003,
                name: 'Aegertenstrasse vis-à-vis 16',
                kind: { oil: false, metal: true, glass: true, textile: true, ...UNKNOWN_KINDS },
                region: 'zurich',
                description: ''
                     
            });
        });
        it('should return entry for basel', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=basel'
            });
            response.statusCode.should.equal(200);
            response.result.result[0].should.deepEqual({
                zip: 4125,
                name: 'Bahnhofstrasse',
                kind: { oil: false, metal: true, glass: true, textile: false, ...UNKNOWN_KINDS },
                region: 'basel',
                description: ''
                     
            });
        });
        it('should return entry for stgallen', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=stgallen'
            });
            response.statusCode.should.equal(200);
            response.result.result[0].should.deepEqual({
                zip: '',
                name: 'Ahornstrasse',
                kind: { oil: false, metal: true, glass: true, textile: true, ...UNKNOWN_KINDS },
                region: 'stgallen',
                description: ''
                     
            });
        });
        it('should return entry for thalwil', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil'
            });
            response.statusCode.should.equal(200);
            response.result.result[0].should.deepEqual({
                zip: 8800,
                name: 'Alter Schiessstand, Dorfstrasse 71',
                kind: { oil: true, metal: true, glass: true, textile: true, ...UNKNOWN_KINDS },
                region: 'thalwil',
                description: ''
                     
            });
        });
        it('should return an error for inexisting region', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=xyz'
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/stations API with the optional station types', function() {
        it('should return true and false for zug', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=zug'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.be.above(0);
            response.result.result.forEach((s) => {
                Object.keys(UNKNOWN_KINDS).forEach((type) => s.kind[type].should.be.a.Boolean());
                s.kind.metal.should.equal(s.kind.cans || s.kind.scrap_metal);
            });
        });
        Object.keys(UNKNOWN_KINDS).forEach((type) => {
            [true, false].forEach((value) => {
                it(`should filter by ${type}=${value} without the unknown ones`, async function() {
                    var response = await server.inject({
                        method: 'GET',
                        url: `/api/stations?${type}=${value}&sort=${type}`
                    });
                    response.statusCode.should.equal(200);
                    response.result.result.forEach((s) => {
                        s.region.should.equal('zug');
                        s.kind[type].should.equal(value);
                    });
                });
            });
        });
        it('should reject an invalid value', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?batteries=maybe'
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/stations API with sort parameter', function() {
        it('should return entry for thalwil with sort=name:desc', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&sort=name:desc'
            });
            response.statusCode.should.equal(200);
            response.result.result[0].should.deepEqual({
                zip: 8800,
                name: 'Tödistrasse, beim Schulhaus Feld',
                kind: { oil: false, metal: true, glass: true, textile: true, ...UNKNOWN_KINDS },
                region: 'thalwil',
                description: ''
                     
            });
        });
        it('should return an error for wrong sort parameter', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&sort=xyz'
            });
            response.statusCode.should.equal(400);
        });
        it('should reject SQL in the sort parameter', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&sort=' + encodeURIComponent('(SELECT 1)')
            });
            response.statusCode.should.equal(400);
        });
        it('should reject an invalid sort order', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&sort=' + encodeURIComponent('name:desc;--')
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/stations API with name parameter', function() {
        it('should find stations by a case-insensitive part of the name', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&name=tödistrasse'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.be.above(0);
            response.result.result.forEach((s) => s.name.should.match(/tödistrasse/i));
        });
        it('should support anchored regex in the name', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/stations?region=thalwil&name=' + encodeURIComponent('^Tödi')
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.be.above(0);
            response.result.result.forEach((s) => s.name.should.startWith('Tödi'));
        });
    });

    describe('/api/regions.json is working', function() {
        it('should return the metadata of the regions', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/regions.json'
            });
            response.statusCode.should.equal(200);
            var regions = response.result.result;
            regions.length.should.equal(response.result._metadata.total_count);
            regions.forEach(function(r) {
                r.should.have.properties('region', 'name', 'canton', 'bfs', 'types');
            });
            var byKey = Object.fromEntries(regions.map((r) => [r.region, r]));
            byKey.langnau.name.should.equal('Langnau a. A.');
            byKey.luzern.should.containEql({ canton: 'LU', bfs: 1061, area_type: 'street' });
            byKey.luzern.places.should.containEql('Littau');
            byKey.zurich.area_type.should.equal('zip');
            byKey.thalwil.area_label.should.equal('Zone A–C');
            regions.filter((r) => r.last_date).length.should.be.above(0);
            regions.filter((r) => r.last_date).forEach(function(r) {
                r.first_date.should.match(/^\d{4}-\d{2}-\d{2}$/);
                r.last_date.should.match(/^\d{4}-\d{2}-\d{2}$/);
                (r.first_date <= r.last_date).should.be.true();
            });
        });
    });

    describe('/api/parameter/regions is working', function() {
        it('should return the correct parameters', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/regions'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(1019);
            response.result.result.length.should.equal(1019);
            response.result.result.should.deepEqual([
                'aadorf',
                'aarau',
                'aarburg',
                'aarwangen',
                'acquarossa',
                'adelboden',
                'adligenswil',
                'adliswil',
                'aefligen',
                'aesch-bl',
                'aesch-zh',
                'affeltrangen',
                'affoltern-am-albis',
                'aigle',
                'airolo',
                'alberswil',
                'albula-alvra',
                'alpnach',
                'alpthal',
                'altdorf-ur',
                'altendorf',
                'altikon',
                'altnau',
                'altstaetten',
                'amlikon-bissegg',
                'ammerswil',
                'amriswil',
                'andeer',
                'andelfingen',
                'andermatt',
                'andwil',
                'anwil',
                'appenzell',
                'arbon',
                'arni-ag',
                'arth',
                'attinghausen',
                'au-sg',
                'aubonne',
                'auenstein',
                'avenches',
                'avers',
                'avry',
                'baar',
                'bachs',
                'bad-ragaz',
                'baden',
                'baeriswil',
                'baetterkinden',
                'balgach',
                'ballwil',
                'basadingen-schlattingen',
                'basel',
                'bassersdorf',
                'bauma',
                'beckenried',
                'bedretto',
                'beinwil-ag',
                'beinwil-am-see',
                'bellikon',
                'belp',
                'belprahon',
                'benken-sg',
                'benken-zh',
                'bennwil',
                'berg-am-irchel',
                'berg-sg',
                'berg-tg',
                'bergdietikon',
                'berguen-filisur',
                'berikon',
                'berlingen',
                'bern',
                'berneck',
                'bettingen',
                'bettlach',
                'bettwiesen',
                'bettwil',
                'bever',
                'bex',
                'biasca',
                'biberstein',
                'bichelsee-balterswil',
                'biel',
                'bioggio',
                'birmensdorf',
                'birmenstorf',
                'birr',
                'birrwil',
                'birwinken',
                'bischofszell',
                'bissone',
                'blauen',
                'blenio',
                'boesingen',
                'bolligen',
                'bonaduz',
                'boniswil',
                'bonstetten',
                'bottenwil',
                'bottighofen',
                'boudry',
                'bourg-en-lavaux',
                'braunau',
                'bregaglia',
                'breil-brigels',
                'breitenbach',
                'bremgarten-ag',
                'brislach',
                'broc',
                'brot-plamboz',
                'bruegg',
                'brugg',
                'bubikon',
                'buch-am-irchel',
                'buch-sh',
                'buchberg',
                'buchegg',
                'buchrain',
                'buchs-ag',
                'buchs-sg',
                'buchs-zh',
                'buckten',
                'buehler',
                'buelach',
                'buenzen',
                'bueren-an-der-aare',
                'buerglen-tg',
                'buerglen-ur',
                'bueron',
                'buetschwil-ganterschwil',
                'buettikon',
                'bulle',
                'buochs',
                'burgdorf',
                'buseno',
                'bussigny',
                'bussnang',
                'buttwil',
                'buus',
                'calanca',
                'cama',
                'carouge',
                'castaneda',
                'castel-san-pietro',
                'cazis',
                'celerina',
                'cham',
                'champoz',
                'chardonne',
                'chavannes-pres-renens',
                'chene-bougeries',
                'chiasso',
                'chur',
                'coldrerio',
                'collombey-muraz',
                'conters-im-praettigau',
                'corcelles-be',
                'corminboeuf',
                'cormoret',
                'cornaux',
                'corsier-sur-vevey',
                'cottens-fr',
                'courgevaux',
                'courrendlin',
                'courroux',
                'court',
                'courtedoux',
                'courtelary',
                'courtepin',
                'courtetelle',
                'cremines',
                'cressier-fr',
                'cressier-ne',
                'dachsen',
                'daegerlen',
                'daeniken',
                'daenikon',
                'daettlikon',
                'dagmersellen',
                'dallenwil',
                'dalpe',
                'davos',
                'degersheim',
                'deisswil',
                'deitingen',
                'delemont',
                'develier',
                'diegten',
                'dielsdorf',
                'diepoldsau',
                'dierikon',
                'diessenhofen',
                'dietikon',
                'dietlikon',
                'dietwil',
                'dinhard',
                'dintikon',
                'dittingen',
                'domat-ems',
                'domleschg',
                'dorf-zh',
                'dornach',
                'dozwil',
                'duebendorf',
                'duedingen',
                'duernten',
                'duerrenaesch',
                'duggingen',
                'dulliken',
                'ebikon',
                'ebnat-kappel',
                'echallens',
                'echandens',
                'echarlens',
                'echichens',
                'ecublens-vd',
                'egerkingen',
                'egg',
                'eggenwil',
                'eggersriet',
                'eglisau',
                'egliswil',
                'egnach',
                'egolzwil',
                'ehrendingen',
                'eichberg',
                'einsiedeln',
                'ellikon-an-der-thur',
                'elsau',
                'embrach',
                'emmen',
                'emmetten',
                'endingen',
                'engelberg',
                'ennetbaden',
                'ennetbuergen',
                'ennetmoos',
                'erlen',
                'erlenbach',
                'erlinsbach-ag',
                'erlinsbach-so',
                'ermatingen',
                'ermensee',
                'ersigen',
                'erstfeld',
                'eschenbach-sg',
                'eschenz',
                'eschert',
                'eschlikon',
                'escholzmatt-marbach',
                'etoy',
                'ettiswil',
                'evionnaz',
                'faellanden',
                'fahrwangen',
                'faido',
                'falera',
                'fehraltorf',
                'felben-wellhausen',
                'felsberg',
                'ferenbalm',
                'ferrera',
                'feuerthalen',
                'fideris',
                'finsterhennen',
                'fischbach-goeslikon',
                'fischbach-lu',
                'fischingen',
                'fislisbach',
                'flaach',
                'flawil',
                'flerden',
                'flims',
                'flueelen',
                'flums',
                'founex',
                'fraeschels',
                'fraubrunnen',
                'frauenfeld',
                'freienbach',
                'freienstein-teufen',
                'fribourg',
                'frutigen',
                'fuerstenau',
                'fulenbach',
                'gachnang',
                'gaechlingen',
                'gais',
                'gaiserwald',
                'galgenen',
                'gams',
                'gansingen',
                'gebenstorf',
                'geltwil',
                'geneve',
                'gerlafingen',
                'geroldswil',
                'gersau',
                'geuensee',
                'giffers',
                'gimel',
                'giornico',
                'gipf-oberfrick',
                'gisikon',
                'giswil',
                'givisiez',
                'gland',
                'glarus',
                'glarus-nord',
                'glarus-sued',
                'glattfelden',
                'goeschenen',
                'goldach',
                'gommiswald',
                'gontenschwil',
                'gossau-sg',
                'gossau-zh',
                'gottlieben',
                'grandval',
                'grandvillard',
                'granges-paccot',
                'greifensee',
                'greng',
                'grindelwald',
                'grolley-ponthaux',
                'grono',
                'grossaffoltern',
                'grossdietwil',
                'grosshoechstetten',
                'grub-ar',
                'grueningen',
                'guettingen',
                'gunzgen',
                'gurbrue',
                'gurmels',
                'gurtnellen',
                'haefelfingen',
                'haegendorf',
                'haeggenschwil',
                'haegglingen',
                'hagenbuch',
                'hallau',
                'hallwil',
                'hauptwil-gottshaus',
                'haut-intyamon',
                'hefenhofen',
                'heiden',
                'heimberg',
                'hellikon',
                'hemishofen',
                'hemmiken',
                'henggart',
                'herdern',
                'hergiswil',
                'hergiswil-lu',
                'herisau',
                'herrliberg',
                'hildisrieden',
                'hilterfingen',
                'hindelbank',
                'hinwil',
                'hirschthal',
                'hittnau',
                'hochdorf',
                'hochfelden',
                'hoeri',
                'hofstetten-flueh',
                'hohentannen',
                'holderbank-ag',
                'hombrechtikon',
                'homburg',
                'horgen',
                'horn',
                'horw',
                'hospental',
                'huenenberg',
                'huentwangen',
                'huettlingen',
                'huettwilen',
                'hundwil',
                'hunzenschwil',
                'huttwil',
                'iffwil',
                'illnau-effretikon',
                'ingenbohl',
                'ins',
                'interlaken',
                'inwil',
                'isenthal',
                'islisberg',
                'ittigen',
                'jegenstorf',
                'jenaz',
                'jonen',
                'jonschwil',
                'kaenerkinden',
                'kaiseraugst',
                'kallern',
                'kallnach',
                'kaltbrunn',
                'kappel-am-albis',
                'kappel-so',
                'kehrsatz',
                'kemmental',
                'kernenried',
                'kerns',
                'kerzers',
                'kesswil',
                'kilchberg',
                'kilchberg-bl',
                'killwangen',
                'kirchberg-be',
                'kirchberg-sg',
                'kirchlindach',
                'kleinandelfingen',
                'kleinboesingen',
                'klingnau',
                'klosters',
                'kloten',
                'koblenz',
                'koelliken',
                'koeniz',
                'konolfingen',
                'koppigen',
                'kradolf-schoenenberg',
                'krauchthal',
                'kreuzlingen',
                'kriechenwil',
                'kriens',
                'kueblis',
                'kuenten',
                'kuesnacht',
                'kuessnacht',
                'la-chaux-de-fonds',
                'la-ferriere',
                'la-neuveville',
                'la-punt-chamues-ch',
                'la-tour-de-peilz',
                'laax',
                'lachen',
                'lajoux-ju',
                'lancy',
                'landquart',
                'langendorf',
                'langenthal',
                'langnau',
                'langnau-im-emmental',
                'langrickenbach',
                'lantsch-lenz',
                'lauerz',
                'laufen-uhwiesen',
                'laufenburg',
                'lausanne',
                'lauterbrunnen',
                'lauwil',
                'le-bemont-ju',
                'le-grand-saconnex',
                'le-landeron',
                'le-locle',
                'le-mont-sur-lausanne',
                'le-noirmont',
                'lengnau-be',
                'lengwil',
                'les-bois',
                'les-breuleux',
                'les-enfers',
                'les-genevez-ju',
                'les-ponts-de-martel',
                'leuggern',
                'leutwil',
                'lichtensteig',
                'liedertswil',
                'liestal',
                'lignieres',
                'lindau',
                'locarno',
                'lommis',
                'lommiswil',
                'lostallo',
                'lostorf',
                'loveresse',
                'lucens',
                'luetisburg',
                'luetzelflueh',
                'lufingen',
                'lungern',
                'luterbach',
                'lutry',
                'lutzenberg',
                'luzein',
                'luzern',
                'lyss',
                'madiswil',
                'madulain',
                'maegenwil',
                'maennedorf',
                'maerstetten',
                'maienfeld',
                'malans',
                'malters',
                'mammern',
                'manno',
                'marbach-sg',
                'marly',
                'marthalen',
                'martigny',
                'masein',
                'massongex',
                'matran',
                'mattstetten',
                'matzingen',
                'maur',
                'meggen',
                'meierskappel',
                'meikirch',
                'meilen',
                'meisterschwanden',
                'mellingen',
                'mels',
                'mendrisio',
                'menziken',
                'menzingen',
                'merenschwand',
                'mesocco',
                'meyriez',
                'milvignes',
                'misery-courtion',
                'moehlin',
                'moenchaltorf',
                'moenthal',
                'moeriken-wildegg',
                'moerschwil',
                'mont-tramelan',
                'mont-vully',
                'montfaucon',
                'monthey',
                'montreux',
                'moosseedorf',
                'morbio-inferiore',
                'morges',
                'morlon',
                'morschach',
                'mosnang',
                'moudon',
                'moutier',
                'muellheim',
                'muelligen',
                'muenchenbuchsee',
                'muenchenstein',
                'muenchenwiler',
                'muenchwilen-ag',
                'muenchwilen-tg',
                'muensingen',
                'muensterlingen',
                'muhen',
                'mumpf',
                'muntelier',
                'muntogna-da-schons',
                'muolen',
                'muotathal',
                'muralto',
                'murgenthal',
                'muri-bei-bern',
                'muriaux',
                'murten',
                'muttenz',
                'naters',
                'neckertal',
                'neerach',
                'neftenbach',
                'nesslau',
                'neuendorf',
                'neuenegg',
                'neuenhof',
                'neuheim',
                'neunforn',
                'nidau',
                'niederbueren',
                'niederdorf',
                'niederglatt',
                'niedergoesgen',
                'niederhasli',
                'niederhelfenschwil',
                'niederlenz',
                'niederrohrdorf',
                'niederweningen',
                'nods',
                'novazzano',
                'nuerensdorf',
                'nusshof',
                'nyon',
                'oberaegeri',
                'oberbueren',
                'oberdiessbach',
                'oberdorf-bl',
                'oberdorf-nw',
                'oberembrach',
                'oberengstringen',
                'oberentfelden',
                'obergoesgen',
                'oberhallau',
                'oberhofen-be',
                'oberiberg',
                'oberkirch',
                'oberkulm',
                'oberlunkhofen',
                'obermumpf',
                'oberrieden',
                'oberriet',
                'oberrohrdorf',
                'obersiggenthal',
                'oberuzwil',
                'oberweningen',
                'oberwil-bl',
                'obfelden',
                'oensingen',
                'oeschgen',
                'oetwil-an-der-limmat',
                'oftringen',
                'olsberg',
                'olten',
                'oltingen',
                'onex',
                'opfikon',
                'orbe',
                'orvin',
                'ossingen',
                'ostermundigen',
                'othmarsingen',
                'payerne',
                'penthalaz',
                'perrefitte',
                'personico',
                'pery-la-heutte',
                'petit-val',
                'pfaefers',
                'pfaeffikon',
                'pfeffingen',
                'pfungen',
                'pfyn',
                'pierrafortscha',
                'pieterlen',
                'plaffeien',
                'plan-les-ouates',
                'plasselb',
                'plateau-de-diesse',
                'pollegio',
                'pont-la-ville',
                'pontresina',
                'porrentruy',
                'port',
                'pratteln',
                'preverenges',
                'prez',
                'prilly',
                'quarten',
                'quinto',
                'rain',
                'ramsen',
                'raperswilen',
                'rapperswil',
                'rapperswil-jona',
                'realp',
                'rebevelier',
                'rebstein',
                'recherswil',
                'rechthalten',
                'regensdorf',
                'rehetobel',
                'reichenburg',
                'reigoldswil',
                'reinach-ag',
                'remetschwil',
                'renan',
                'renens',
                'rhaezuens',
                'rheinau',
                'rheineck',
                'rheinfelden',
                'rheinwald',
                'richterswil',
                'rickenbach-bl',
                'rickenbach-so',
                'rickenbach-tg',
                'rickenbach-zh',
                'riddes',
                'ried-bei-kerzers',
                'riehen',
                'rifferswil',
                'riggisberg',
                'ringgenberg',
                'risch',
                'riviera',
                'rochefort',
                'roches-be',
                'roggwil-be',
                'roggwil-tg',
                'rolle',
                'romanshorn',
                'romont-be',
                'romont-fr',
                'rongellen',
                'root',
                'rorbas',
                'rorschach',
                'rorschacherberg',
                'rossa',
                'rothenbrunnen',
                'rothenburg',
                'rothenfluh',
                'rothenthurm',
                'rothrist',
                'rottenschwil',
                'roveredo-gr',
                'rueegsau',
                'ruemlang',
                'rueschlikon',
                'ruethi-sg',
                'rueti-zh',
                'rumendingen',
                'rupperswil',
                'russikon',
                'ruswil',
                's-chanf',
                'sachseln',
                'safenwil',
                'safiental',
                'saicourt',
                'saint-aubin-fr',
                'saint-brais',
                'saint-leonard',
                'saint-maurice',
                'saint-sulpice-vd',
                'salenstein',
                'salmsach',
                'samedan',
                'samnaun',
                'san-vittore',
                'santa-maria-in-calanca',
                'sargans',
                'sarmenstorf',
                'sarnen',
                'sattel',
                'sauge',
                'saxon',
                'schaffhausen',
                'schafisheim',
                'scharans',
                'schattdorf',
                'schelten',
                'schiers',
                'schlatt-tg',
                'schlatt-zh',
                'schleinikon',
                'schlierbach',
                'schlieren',
                'schlossrued',
                'schluein',
                'schmerikon',
                'schmiedrued',
                'schmitten-fr',
                'schmitten-gr',
                'schneisingen',
                'schoefflisdorf',
                'schoenenbuch',
                'schoenengrund',
                'schoenenwerd',
                'schoenholzerswilen',
                'schuebelbach',
                'schuepfen',
                'schwarzenberg',
                'schwarzenburg',
                'schwellbrunn',
                'schwerzenbach',
                'schwyz',
                'seedorf-ur',
                'seegraeben',
                'seelisberg',
                'seengen',
                'seewis-im-praettigau',
                'seltisberg',
                'sennwald',
                'seon',
                'serravalle',
                'seuzach',
                'sevelen',
                'sierre',
                'signau',
                'sigriswil',
                'silenen',
                'sils-im-domleschg',
                'sils-im-engadin',
                'silvaplana',
                'sins',
                'sirnach',
                'siselen',
                'sisikon',
                'sissach',
                'soazza',
                'solothurn',
                'sommeri',
                'sonceboz-sombeval',
                'sonvilier',
                'sorengo',
                'sorens',
                'sorvilier',
                'soubey',
                'speicher',
                'spiez',
                'spiringen',
                'spreitenbach',
                'st-margrethen',
                'st-moritz',
                'st-silvester',
                'stabio',
                'stadel',
                'staefa',
                'staffelbach',
                'stallikon',
                'stammheim',
                'stans',
                'stansstad',
                'starrkirch-wil',
                'staufen',
                'steckborn',
                'steffisburg',
                'stein-am-rhein',
                'stein-ar',
                'steinach',
                'steinen',
                'steinerberg',
                'steinhausen',
                'steinmaur',
                'stetten-ag',
                'stettfurt',
                'stettlen',
                'stgallen',
                'strengelbach',
                'studen',
                'subingen',
                'sufers',
                'suhr',
                'sulgen',
                'sumiswald',
                'sumvitg',
                'sursee',
                'surses',
                'taegerig',
                'taegerwilen',
                'tafers',
                'tamins',
                'tavannes',
                'tecknau',
                'tegerfelden',
                'tenniken',
                'tentlingen',
                'teufen',
                'thal',
                'thalheim-an-der-thur',
                'thalwil',
                'thayngen',
                'thierachern',
                'thuernen',
                'thun',
                'thundorf',
                'thunstetten',
                'thusis',
                'titterten',
                'tobel-taegerschen',
                'toffen',
                'torricella-taverne',
                'tramelan',
                'treiten',
                'triengen',
                'trimbach',
                'trimmis',
                'trin',
                'trogen',
                'truellikon',
                'truttikon',
                'tschappina',
                'tuebach',
                'tuggen',
                'tujetsch',
                'turbenthal',
                'udligenswil',
                'ueberstorf',
                'uerkheim',
                'uesslingen-buch',
                'uetendorf',
                'uetikon',
                'uezwil',
                'uitikon',
                'unteraegeri',
                'untereggen',
                'unterengstringen',
                'unterentfelden',
                'unterkulm',
                'unterlunkhofen',
                'unterschaechen',
                'unterseen',
                'urdorf',
                'urmein',
                'urnaesch',
                'urtenen-schoenbuehl',
                'uster',
                'uttwil',
                'uzwil',
                'val-de-charmey',
                'val-de-travers',
                'val-mara',
                'val-terbi',
                'valbirse',
                'vallon',
                'vaulruz',
                'vaz-obervaz',
                'vechigen',
                'veltheim',
                'vernayaz',
                'vernier',
                'verossaz',
                'versoix',
                'vevey',
                'vezia',
                'villars-sur-glane',
                'villeret',
                'villigen',
                'villmergen',
                'villorsonnens',
                'vilters-wangs',
                'visperterminen',
                'vitznau',
                'volken',
                'volketswil',
                'vordemwald',
                'waedenswil',
                'waeldi',
                'waengi',
                'wagenhausen',
                'walchwil',
                'wald-ar',
                'wald-zh',
                'waldenburg',
                'waldkirch',
                'waldstatt',
                'walenstadt',
                'wallbach',
                'wallisellen',
                'waltenschwil',
                'wangen-bei-olten',
                'wangen-bruttisellen',
                'wangen-sz',
                'wartau',
                'warth-weiningen',
                'wassen',
                'wattwil',
                'wegenstetten',
                'weggis',
                'weiach',
                'weinfelden',
                'weiningen-zh',
                'wengi',
                'wenslingen',
                'wettingen',
                'wettswil',
                'wetzikon',
                'widen',
                'widnau',
                'wiesendangen',
                'wiggiswil',
                'wigoltingen',
                'wil-sg',
                'wil-zh',
                'wilchingen',
                'wildhaus-alt-st-johann',
                'wilen-tg',
                'wileroltigen',
                'wiliberg',
                'willadingen',
                'willisau',
                'windisch',
                'winkel',
                'wintersingen',
                'winterthur',
                'wittenbach',
                'wittinsburg',
                'wittnau',
                'wohlen-ag',
                'wohlen-be',
                'wohlenschwil',
                'wolfenschiessen',
                'wolfhalden',
                'wolfwil',
                'wollerau',
                'worb',
                'wuerenlingen',
                'wuerenlos',
                'wuppenau',
                'wynigen',
                'zeiningen',
                'zell',
                'zetzwil',
                'zihlschlacht-sitterdorf',
                'zillis-reischen',
                'zofingen',
                'zollikofen',
                'zollikon',
                'zuchwil',
                'zufikon',
                'zug',
                'zunzgen',
                'zuoz',
                'zurich',
                'zurzach',
                'zuzwil-be',
                'zuzwil-sg',
                'zweisimmen',
                'zwingen',
            ]);
        });
    });

    describe('/api/parameter/types is working', function() {
        it('should return the correct parameter', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/types'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(14);
            response.result.result.length.should.equal(14);
            response.result.result.should.deepEqual([
                'bulky_goods',
                'cardboard',
                'chipping_service',
                'glass',
                'incombustibles',
                'metal',
                'mobile',
                'oekibus',
                'organic',
                'paper',
                'plastic',
                'special',
                'textile',
                'waste'
            ]);
        });
        it('should return the correct parameter with region basel', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/types?region=basel'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(7);
            response.result.result.length.should.equal(7);
            response.result.result.should.deepEqual([
                'bulky_goods',
                'chipping_service',
                'incombustibles',
                'metal',
                'organic',
                'paper',
                'waste'
            ]);
        });
        it('should return the correct parameter with region thalwil', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/types?region=thalwil'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(7);
            response.result.result.length.should.equal(7);
            response.result.result.should.deepEqual([
                'cardboard',
                'incombustibles',
                'metal',
                'organic',
                'paper',
                'special',
                'waste',
            ]);
        });
        it('should return the correct parameter with region bassersdorf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/types?region=bassersdorf'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(6);
            response.result.result.length.should.equal(6);
            response.result.result.should.deepEqual([
                'bulky_goods',
                'oekibus',
                'organic',
                'paper',
                'special',
                'waste',
            ]);
        });
        it('should return an error with incorrect region', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/types?region=xyz'
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/parameter/areas is working', function() {
        it('should return the correct parameter', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/areas'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(75);
            response.result.result.length.should.equal(75);
            response.result.result[0].should.deepEqual({
                'region': 'basel',
                'area': 'A'
            });
        });
        it('should return the correct parameter with region thalwil', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/areas?region=thalwil'
            });
            response.statusCode.should.equal(200);
            response.result._metadata.total_count.should.equal(3);
            response.result.result.length.should.equal(3);
            response.result.result.should.deepEqual([
                {'region': 'thalwil', 'area': 'A'},
                {'region': 'thalwil', 'area': 'B'},
                {'region': 'thalwil', 'area': 'C'}
            ]);
        });
        it('should return an error with incorrect region', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/parameter/areas?region=xyz'
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/calendar is working', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar'
            });
            response.statusCode.should.equal(200);
        });
    });

    describe('/api/calendar.ics is working', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.ics'
            });
            response.statusCode.should.equal(200);
        });
    });

    describe('default limit depends on the format', function() {
        var countEvents = function(ics) {
            return (ics.match(/BEGIN:VEVENT/g) || []).length;
        };
        it('should return up to 500 entries as JSON', async function() {
            var response = await server.inject({ method: 'GET', url: '/api/calendar.json?region=basel' });
            response.statusCode.should.equal(200);
            response.result._metadata.row_count.should.equal(500);
            response.result._metadata.total_count.should.be.above(500);
        });
        it('should return all entries (up to 10000) as ICS', async function() {
            var json = await server.inject({ method: 'GET', url: '/api/calendar.json?region=basel&limit=1' });
            var response = await server.inject({ method: 'GET', url: '/api/calendar.ics?region=basel' });
            response.statusCode.should.equal(200);
            countEvents(response.payload).should.equal(json.result._metadata.total_count);
        });
        it('should use the ICS default when requested with the Accept header', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar?region=basel',
                headers: { accept: 'text/calendar' }
            });
            response.statusCode.should.equal(200);
            countEvents(response.payload).should.be.above(500);
        });
        it('should respect an explicit limit for ICS', async function() {
            var response = await server.inject({ method: 'GET', url: '/api/calendar.ics?region=basel&limit=10' });
            response.statusCode.should.equal(200);
            countEvents(response.payload).should.equal(10);
        });
    });

    describe('/api/calendar.json is working', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json'
            });
            response.statusCode.should.equal(200);
        });
    });

    describe('/api/calendar.json?types=mobile is working', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?types=mobile'
            });
            response.statusCode.should.equal(200);
        });
    });

    describe('/api/calendar.json API is returning records', function() {
        it('should return several results', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json'
            });
            response.statusCode.should.equal(200);
            (response.result._metadata.total_count).should.be.above(0);
        });
    });

    describe('/api/calendar.json API is returning a correct entry', function() {
        it('should return something', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?types=paper&types=cardboard&zip=8038&lang=de&start=2023-01-01&end=2023-01-16&sort=date'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 2, 'row_count': 2},
                'result': [{
                    'date': '2023-01-09',
                    'region': 'zurich',
                    'zip': 8038,
                    'area': '8038',
                    'waste_type': 'paper',
                    'station': '',
                    'description': ''
                },
                {
                    'date': '2023-01-16',
                    'region': 'zurich',
                    'zip': 8038,
                    'area': '8038',
                    'waste_type': 'cardboard',
                    'station': '',
                    'description': ''
                }]
            });
        });
        it('should return an error with incorrect sort parameter', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?types=paper&types=cardboard&zip=8038&lang=de&start=2023-01-01&end=2023-01-16&sort=xyz'
            });
            response.statusCode.should.equal(400);
        });
    });

    describe('/api/calendar.json API with region parameter', function() {
        it('should return entry for zurich with area=8038', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=zurich&types=paper&area=8038&lang=de&start=2023-01-01&end=2023-12-31&limit=1&sort=date'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 23, 'row_count': 1},
                'result': [{
                    'date': '2023-01-09',
                    'region': 'zurich',
                    'zip': 8038,
                    'area': '8038',
                    'waste_type': 'paper',
                    'station': '',
                    'description': ''
                }]
            });
        });
        it('should return entry for thalwil with area=b', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=thalwil&types=cardboard&area=b&lang=de&start=2023-01-01&end=2023-12-31&limit=1&sort=date'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 2, 'row_count': 1},
                'result': [{
                    'date': '2023-09-14',
                    'region': 'thalwil',
                    'zip': 8800,
                    'area': 'b',
                    'waste_type': 'cardboard',
                    'station': '',
                    'description': ''
                }]
            });
        });
        it('should return entry for basel with area=e', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=basel&types=waste&area=e&lang=de&start=2023-01-01&end=2023-12-31&limit=1&sort=date'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 104, 'row_count': 1},
                'result': [{
                    'date': '2023-01-03',
                    'region': 'basel',
                    'area': 'e',
                    'zip': '',
                    'station': '',
                    'waste_type': 'waste',
                    'description': ''
                }]
            });
        });
        it('should return entry for stgallen with area=f', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=stgallen&types=cardboard&area=f&lang=de&start=2023-01-01&end=2023-12-31&limit=1&sort=date'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 13, 'row_count': 1},
                'result': [{
                    'date': '2023-01-23',
                    'region': 'stgallen',
                    'area': 'f',
                    'zip': '',
                    'station': '',
                    'waste_type': 'cardboard',
                    'description': ''
                }]
            });
        });
    });

    describe('/api/calendar.json with zip and area parameter', function() {
        it('should return a correct entry for 8800', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?zip=8800&area=a&limit=1&sort=date&end=2023-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 11, 'row_count': 1},
                'result': [{
                    'date': '2023-01-03',
                    'region': 'thalwil',
                    'zip': 8800,
                    'area': 'a',
                    'station': '',
                    'waste_type': 'waste',
                    'description': ''
                }]
            });
        });
        it('should return a correct entries for 8800 (with and without area)', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?zip=8800&area=b&limit=2&start=2024-06-25&end=2024-06-25&sort=date,area:desc'
            });
            response.statusCode.should.equal(200);
            response.result.should.deepEqual({
                '_metadata': {'total_count': 2, 'row_count': 2},
                'result': [{
                    'date': '2024-06-25',
                    'region': 'thalwil',
                    'zip': 8800,
                    'area': 'b',
                    'station': '',
                    'waste_type': 'waste',
                    'description': ''
                },
                {
                    'date': '2024-06-25',
                    'region': 'thalwil',
                    'zip': 8800,
                    'area': '',
                    'station': '',
                    'waste_type': 'special',
                    'description': ''
                }]
            });
        });
    });
    describe('/api/calendar.json for Bassersdorf (no areas, oekibus)', function() {
        it('should return a correct entry for bassersdorf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=bassersdorf&limit=100&sort=date,waste_type:desc&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(100);
            response.result._metadata.should.deepEqual({
                'total_count': 218,
                'row_count': 100,
            });
            response.result.result[0].should.deepEqual({
                'date': '2024-01-03',
                'region': 'bassersdorf',
                'zip': 8303,
                'area': '',
                'station': '',
                'waste_type': 'organic',
                'description': ''
            });
        });
        it('should return a correct entry for oekibus bassersdorf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=bassersdorf&types=oekibus&sort=date&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(50);
            response.result._metadata.should.deepEqual({
                'total_count': 50,
                'row_count': 50,
            });
            response.result.result[1].should.deepEqual({
                'date': '2024-01-10',
                'region': 'bassersdorf',
                'zip': 8303,
                'area': '',
                'station': '',
                'waste_type': 'oekibus',
                'description': 'Ökibus am Morgen'
            });
        });
        it('should return a correct entry for paper bassersdorf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=bassersdorf&types=paper&sort=date&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(6);
            response.result._metadata.should.deepEqual({
                'total_count': 6,
                'row_count': 6,
            });
            response.result.result[0].should.deepEqual({
                'date': '2024-01-13',
                'region': 'bassersdorf',
                'zip': 8303,
                'area': '',
                'station': '',
                'waste_type': 'paper',
                'description': ''
            });
        });
    });

    describe('/api/calendar.json for Embrach', function() {
        it('should return a correct entry for embrach', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=embrach&sort=date,waste_type&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(368);
            response.result._metadata.should.deepEqual({
                'total_count': 368,
                'row_count': 368,
            });
            response.result.result[0].should.deepEqual({
                'date': '2024-01-03',
                'region': 'embrach',
                'zip': 8424,
                'area': 'ost',
                'station': '',
                'waste_type': 'bulky_goods',
                'description': ''
            });
        });
        it('should return a correct entry for cardboard embrach', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=embrach&sort=date,waste_type&start=2024-01-01&end=2024-12-31&types=cardboard'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(26);
            response.result._metadata.should.deepEqual({
                'total_count': 26,
                'row_count': 26,
            });
            response.result.result[1].should.deepEqual({
                'date': '2024-01-25',
                'region': 'embrach',
                'zip': 8424,
                'area': '',
                'station': '',
                'waste_type': 'cardboard',
                'description': ''
            });
        });
        it('should return a correct entry for organic embrach area=west', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=embrach&types=organic&area=west&sort=date&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(47);
            response.result._metadata.should.deepEqual({
                'total_count': 47,
                'row_count': 47,
            });
            response.result.result[2].should.deepEqual({
                'date': '2024-02-05',
                'region': 'embrach',
                'zip': 8424,
                'area': 'west',
                'station': '',
                'waste_type': 'organic',
                'description': ''
            });
        });
    });

    describe('/api/calendar.json for Dübendorf', function() {
        it('should return a correct entry for duebendorf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=duebendorf&sort=date,waste_type,area&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(500);
            response.result._metadata.should.deepEqual({
                'total_count': 783,
                'row_count': 500,
            });
            response.result.result[1].should.deepEqual({
                'date': '2024-01-03',
                'region': 'duebendorf',
                'zip': 8600,
                'area': '4',
                'station': '',
                'waste_type': 'organic',
                'description': ''
            });
        });
        it('should return a correct entry for waste duebendorf area=2', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=duebendorf&area=2&sort=date,waste_type&start=2024-01-01&end=2024-12-31&types=waste'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(52);
            response.result._metadata.should.deepEqual({
                'total_count': 52,
                'row_count': 52,
            });
            response.result.result[2].should.deepEqual({
                'date': '2024-01-16',
                'region': 'duebendorf',
                'zip': 8600,
                'area': '2',
                'station': '',
                'waste_type': 'waste',
                'description': ''
            });
        });
        it('should return a correct entry for oekibus duebendorf area=oekibus-donnerstag', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=duebendorf&types=oekibus&area=oekibus-donnerstag&sort=date&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(50);
            response.result._metadata.should.deepEqual({
                'total_count': 50,
                'row_count': 50,
            });
            response.result.result[2].should.deepEqual({
                'date': '2024-01-18',
                'region': 'duebendorf',
                'zip': 8600,
                'area': 'oekibus-donnerstag',
                'station': '',
                'waste_type': 'oekibus',
                'description': '08.00–08.20 Kunklerstrasse 15\n08.30–08.50 Dietlikonstrasse (Parkplatz Flugfeld)\n09.00–09.20 Zwinggartenstrasse 55–65\n09.30–09.50 Kriesbachstrasse 61\n10.00–10.20 Grundstrasse 28–34 (Zwinggartenparkplatz)\n10.30–10.50 Bühlwiesenstrasse 3\n13.30–13.50 Ringwiesen (Zionshalle)\n14.00–14.20 Wasserfurren 15\n14.30–14.50 Stettbach (Milchhüsli / Stettbach-Lädeli)\n15.00–15.20 Meisenrain 39\n15.25–15.45 Alte Gockhauserstrasse 2\n15.50–16.10 Tichelrütistrasse 6\n16.15–16.35 Untere Geerenstrasse 61 (Holzkorporation)\n'
            });
        });
    });

    describe('/api/calendar.json with multiple areas', function() {
        it('should return the entries of all given areas', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=duebendorf&area=2&area=oekibus-dienstag&start=2024-01-01&end=2024-12-31&limit=5000'
            });
            response.statusCode.should.equal(200);
            var areas = Array.from(new Set(response.result.result.map(function(e) { return e.area; }))).sort();
            areas.should.deepEqual(['2', 'oekibus-dienstag']);
        });
    });

    describe('/api/calendar.json for Wangen-Brüttisellen', function() {
        it('should return a correct entry for wangen-bruttisellen', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=wangen-bruttisellen&sort=date,waste_type,area&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(144);
            response.result._metadata.should.deepEqual({
                'total_count': 144,
                'row_count': 144,
            });
            response.result.result[0].should.deepEqual({
                'date': '2024-01-03',
                'region': 'wangen-bruttisellen',
                'zip': 8306,
                'area': '',
                'station': '',
                'waste_type': 'cardboard',
                'description': ''
            });
        });
        it('should return a correct entry for wangen-bruttisellen paper', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.json?region=wangen-bruttisellen&sort=date,waste_type&start=2024-01-01&end=2024-12-31&types=paper'
            });
            response.statusCode.should.equal(200);
            response.result.result.length.should.equal(12);
            response.result._metadata.should.deepEqual({
                'total_count': 12,
                'row_count': 12,
            });
            response.result.result[2].should.deepEqual({
                'date': '2024-03-02',
                'region': 'wangen-bruttisellen',
                'zip': 8306,
                'area': '',
                'station': '',
                'waste_type': 'paper',
                'description': ''
            });
        });
    });

    describe('/api/calendar.ics API is returning a correct entry', function() {
        it('should return something', async function() {
            var expectedLines = [
                'BEGIN:VCALENDAR',
                'VERSION:2.0',
                'PRODID:-//metaodi//openerz//EN',
                'NAME:OpenERZ',
                'X-WR-CALNAME:OpenERZ',
                'DESCRIPTION:Entsorungskalender',
                'X-WR-CALDESC:Entsorungskalender',
                'TIMEZONE-ID:Europe/Zurich',
                'TZID:Europe/Zurich',
                'X-WR-TIMEZONE:Europe/Zurich',
                'BEGIN:VEVENT',
                'SUMMARY:Altpapier\\, PLZ: 8038',
                'LOCATION:PLZ: 8038',
                'DESCRIPTION:Altpapier-Kalender',
                'DTSTART;VALUE=DATE:20230109',
                'DTEND;VALUE=DATE:20230110',
                'END:VEVENT',
                'BEGIN:VEVENT',
                'SUMMARY:Karton\\, PLZ: 8038',
                'LOCATION:PLZ: 8038',
                'DESCRIPTION:Kartonabfuhr-Kalender',
                'DTSTART;VALUE=DATE:20230116',
                'DTEND;VALUE=DATE:20230117',
                'END:VEVENT',
                'END:VCALENDAR'
            ];
            var expectedResult = expectedLines.join('\r\n') + '\r\n';
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.ics?types=paper&types=cardboard&zip=8038&lang=de&start=2023-01-01&end=2023-01-20&sort=date'
            });
            response.payload.should.deepEqual(expectedResult);
        });
    });

    describe('/api/calendar.pdf is working', function() {
        var countPages = function(payload) {
            return (payload.toString('latin1').match(/\/Type \/Page\b/g) || []).length;
        };

        it('should return a PDF with two pages per year', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.pdf?region=zurich&zip=8038&lang=de&start=2023-01-01&end=2023-12-31'
            });
            response.statusCode.should.equal(200);
            response.headers['content-type'].should.equal('application/pdf');
            response.headers['content-disposition'].should.equal('attachment; filename="openerz-zurich-8038-2023.pdf"');
            response.rawPayload.slice(0, 5).toString().should.equal('%PDF-');
            countPages(response.rawPayload).should.equal(2);
        });

        it('should be returned for the Accept header application/pdf', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar?region=zurich&zip=8038&types=paper',
                headers: { accept: 'application/pdf' }
            });
            response.statusCode.should.equal(200);
            response.headers['content-type'].should.equal('application/pdf');
        });

        it('should return a calendar for the year of start/end even without entries', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.pdf?region=basel&start=2030-01-01&end=2030-12-31'
            });
            response.statusCode.should.equal(200);
            countPages(response.rawPayload).should.equal(2);
        });

        it('should support two areas', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.pdf?region=duebendorf&area=2&area=oekibus-dienstag&start=2024-01-01&end=2024-12-31'
            });
            response.statusCode.should.equal(200);
            response.headers['content-disposition'].should.equal('attachment; filename="openerz-duebendorf-2-oekibus-dienstag-2024.pdf"');
            countPages(response.rawPayload).should.equal(2);
        });

        it('should not support more than two areas', async function() {
            var response = await server.inject({
                method: 'GET',
                url: '/api/calendar.pdf?region=duebendorf&area=1&area=2&area=3'
            });
            response.statusCode.should.equal(400);
            response.result.message.should.match(/at most 2 areas/);
        });

        it('should require the region parameter', async function() {
            var response = await server.inject({ method: 'GET', url: '/api/calendar.pdf' });
            response.statusCode.should.equal(400);
            response.result.message.should.match(/region/);
        });
    });
});
