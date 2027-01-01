# Data Sources

The data is either downloaded and converted (typically using a Python script) or generated from a config file.

There are two entities needed for each municipality:

- `calendar` file containing the dates of the different kinds of waste collection, basis of the `/api/calendar` endpoints
- `station` file containing all the waste collection stations, this is the basis of the `/api/stations` endpoint

## Format

### Calendar

The calendar must be available as CSV with the following structure to ensure the seamless import in the database:

1. `region`, region/municipality of the waste collection
    - `aadorf`
    - `aarau`
    - `aarburg`
    - `aarwangen`
    - `acquarossa`
    - `adelboden`
    - `adligenswil`
    - `adliswil`
    - `aefligen`
    - `aesch-bl`
    - `aesch-zh`
    - `affeltrangen`
    - `affoltern-am-albis`
    - `aigle`
    - `airolo`
    - `alberswil`
    - `albula-alvra`
    - `alpnach`
    - `alpthal`
    - `altdorf-ur`
    - `altendorf`
    - `altikon`
    - `altnau`
    - `altstaetten`
    - `amlikon-bissegg`
    - `ammerswil`
    - `amriswil`
    - `andeer`
    - `andelfingen`
    - `andermatt`
    - `andwil`
    - `anwil`
    - `appenzell`
    - `arbon`
    - `arni-ag`
    - `arth`
    - `attinghausen`
    - `au-sg`
    - `aubonne`
    - `auenstein`
    - `avenches`
    - `avers`
    - `avry`
    - `baar`
    - `bachs`
    - `bad-ragaz`
    - `baden`
    - `baeriswil`
    - `baetterkinden`
    - `balgach`
    - `ballwil`
    - `basadingen-schlattingen`
    - `basel`
    - `bassersdorf`
    - `bauma`
    - `beckenried`
    - `bedretto`
    - `beinwil-ag`
    - `beinwil-am-see`
    - `bellikon`
    - `belp`
    - `belprahon`
    - `benken-sg`
    - `benken-zh`
    - `bennwil`
    - `berg-am-irchel`
    - `berg-sg`
    - `berg-tg`
    - `bergdietikon`
    - `berguen-filisur`
    - `berikon`
    - `berlingen`
    - `bern`
    - `berneck`
    - `bettingen`
    - `bettlach`
    - `bettwiesen`
    - `bettwil`
    - `bever`
    - `bex`
    - `biasca`
    - `biberstein`
    - `bichelsee-balterswil`
    - `biel`
    - `bioggio`
    - `birmensdorf`
    - `birmenstorf`
    - `birr`
    - `birrwil`
    - `birwinken`
    - `bischofszell`
    - `bissone`
    - `blauen`
    - `blenio`
    - `boesingen`
    - `bolligen`
    - `bonaduz`
    - `boniswil`
    - `bonstetten`
    - `bottenwil`
    - `bottighofen`
    - `boudry`
    - `bourg-en-lavaux`
    - `braunau`
    - `bregaglia`
    - `breil-brigels`
    - `breitenbach`
    - `bremgarten-ag`
    - `brislach`
    - `broc`
    - `brot-plamboz`
    - `bruegg`
    - `brugg`
    - `bubikon`
    - `buch-am-irchel`
    - `buch-sh`
    - `buchberg`
    - `buchegg`
    - `buchrain`
    - `buchs-ag`
    - `buchs-sg`
    - `buchs-zh`
    - `buckten`
    - `buehler`
    - `buelach`
    - `buenzen`
    - `bueren-an-der-aare`
    - `buerglen-tg`
    - `buerglen-ur`
    - `bueron`
    - `buetschwil-ganterschwil`
    - `buettikon`
    - `bulle`
    - `buochs`
    - `burgdorf`
    - `buseno`
    - `bussigny`
    - `bussnang`
    - `buttwil`
    - `buus`
    - `calanca`
    - `cama`
    - `carouge`
    - `castaneda`
    - `castel-san-pietro`
    - `cazis`
    - `celerina`
    - `cham`
    - `champoz`
    - `chardonne`
    - `chavannes-pres-renens`
    - `chene-bougeries`
    - `chiasso`
    - `chur`
    - `coldrerio`
    - `collombey-muraz`
    - `conters-im-praettigau`
    - `corcelles-be`
    - `corminboeuf`
    - `cormoret`
    - `cornaux`
    - `corsier-sur-vevey`
    - `cottens-fr`
    - `courgevaux`
    - `courrendlin`
    - `courroux`
    - `court`
    - `courtedoux`
    - `courtelary`
    - `courtepin`
    - `courtetelle`
    - `cremines`
    - `cressier-fr`
    - `cressier-ne`
    - `dachsen`
    - `daegerlen`
    - `daeniken`
    - `daenikon`
    - `daettlikon`
    - `dagmersellen`
    - `dallenwil`
    - `dalpe`
    - `davos`
    - `degersheim`
    - `deisswil`
    - `deitingen`
    - `delemont`
    - `develier`
    - `diegten`
    - `dielsdorf`
    - `diepoldsau`
    - `dierikon`
    - `diessenhofen`
    - `dietikon`
    - `dietlikon`
    - `dietwil`
    - `dinhard`
    - `dintikon`
    - `dittingen`
    - `domat-ems`
    - `domleschg`
    - `dorf-zh`
    - `dornach`
    - `dozwil`
    - `duebendorf`
    - `duedingen`
    - `duernten`
    - `duerrenaesch`
    - `duggingen`
    - `dulliken`
    - `ebikon`
    - `ebnat-kappel`
    - `echallens`
    - `echandens`
    - `echarlens`
    - `echichens`
    - `ecublens-vd`
    - `egerkingen`
    - `egg`
    - `eggenwil`
    - `eggersriet`
    - `eglisau`
    - `egliswil`
    - `egnach`
    - `egolzwil`
    - `ehrendingen`
    - `eichberg`
    - `einsiedeln`
    - `ellikon-an-der-thur`
    - `elsau`
    - `embrach`
    - `emmen`
    - `emmetten`
    - `endingen`
    - `engelberg`
    - `ennetbaden`
    - `ennetbuergen`
    - `ennetmoos`
    - `erlen`
    - `erlenbach`
    - `erlinsbach-ag`
    - `erlinsbach-so`
    - `ermatingen`
    - `ermensee`
    - `ersigen`
    - `erstfeld`
    - `eschenbach-sg`
    - `eschenz`
    - `eschert`
    - `eschlikon`
    - `escholzmatt-marbach`
    - `etoy`
    - `ettiswil`
    - `evionnaz`
    - `faellanden`
    - `fahrwangen`
    - `faido`
    - `falera`
    - `fehraltorf`
    - `felben-wellhausen`
    - `felsberg`
    - `ferenbalm`
    - `ferrera`
    - `feuerthalen`
    - `fideris`
    - `finsterhennen`
    - `fischbach-goeslikon`
    - `fischbach-lu`
    - `fischingen`
    - `fislisbach`
    - `flaach`
    - `flawil`
    - `flerden`
    - `flims`
    - `flueelen`
    - `flums`
    - `founex`
    - `fraeschels`
    - `fraubrunnen`
    - `frauenfeld`
    - `freienbach`
    - `freienstein-teufen`
    - `fribourg`
    - `frutigen`
    - `fuerstenau`
    - `fulenbach`
    - `gachnang`
    - `gaechlingen`
    - `gais`
    - `gaiserwald`
    - `galgenen`
    - `gams`
    - `gansingen`
    - `gebenstorf`
    - `geltwil`
    - `geneve`
    - `gerlafingen`
    - `geroldswil`
    - `gersau`
    - `geuensee`
    - `giffers`
    - `gimel`
    - `giornico`
    - `gipf-oberfrick`
    - `gisikon`
    - `giswil`
    - `givisiez`
    - `gland`
    - `glarus`
    - `glarus-nord`
    - `glarus-sued`
    - `glattfelden`
    - `goeschenen`
    - `goldach`
    - `gommiswald`
    - `gontenschwil`
    - `gossau-sg`
    - `gossau-zh`
    - `gottlieben`
    - `grandval`
    - `grandvillard`
    - `granges-paccot`
    - `greifensee`
    - `greng`
    - `grindelwald`
    - `grolley-ponthaux`
    - `grono`
    - `grossaffoltern`
    - `grossdietwil`
    - `grosshoechstetten`
    - `grub-ar`
    - `grueningen`
    - `guettingen`
    - `gunzgen`
    - `gurbrue`
    - `gurmels`
    - `gurtnellen`
    - `haefelfingen`
    - `haegendorf`
    - `haeggenschwil`
    - `haegglingen`
    - `hagenbuch`
    - `hallau`
    - `hallwil`
    - `hauptwil-gottshaus`
    - `haut-intyamon`
    - `hefenhofen`
    - `heiden`
    - `heimberg`
    - `hellikon`
    - `hemishofen`
    - `hemmiken`
    - `henggart`
    - `herdern`
    - `hergiswil`
    - `hergiswil-lu`
    - `herisau`
    - `herrliberg`
    - `hildisrieden`
    - `hilterfingen`
    - `hindelbank`
    - `hinwil`
    - `hirschthal`
    - `hittnau`
    - `hochdorf`
    - `hochfelden`
    - `hoeri`
    - `hofstetten-flueh`
    - `hohentannen`
    - `holderbank-ag`
    - `hombrechtikon`
    - `homburg`
    - `horgen`
    - `horn`
    - `horw`
    - `hospental`
    - `huenenberg`
    - `huentwangen`
    - `huettlingen`
    - `huettwilen`
    - `hundwil`
    - `hunzenschwil`
    - `huttwil`
    - `iffwil`
    - `illnau-effretikon`
    - `ingenbohl`
    - `ins`
    - `interlaken`
    - `inwil`
    - `isenthal`
    - `islisberg`
    - `ittigen`
    - `jegenstorf`
    - `jenaz`
    - `jonen`
    - `jonschwil`
    - `kaenerkinden`
    - `kaiseraugst`
    - `kallern`
    - `kallnach`
    - `kaltbrunn`
    - `kappel-am-albis`
    - `kappel-so`
    - `kehrsatz`
    - `kemmental`
    - `kernenried`
    - `kerns`
    - `kerzers`
    - `kesswil`
    - `kilchberg`
    - `kilchberg-bl`
    - `killwangen`
    - `kirchberg-be`
    - `kirchberg-sg`
    - `kirchlindach`
    - `kleinandelfingen`
    - `kleinboesingen`
    - `klingnau`
    - `klosters`
    - `kloten`
    - `koblenz`
    - `koelliken`
    - `koeniz`
    - `konolfingen`
    - `koppigen`
    - `kradolf-schoenenberg`
    - `krauchthal`
    - `kreuzlingen`
    - `kriechenwil`
    - `kriens`
    - `kueblis`
    - `kuenten`
    - `kuesnacht`
    - `kuessnacht`
    - `la-chaux-de-fonds`
    - `la-ferriere`
    - `la-neuveville`
    - `la-punt-chamues-ch`
    - `la-tour-de-peilz`
    - `laax`
    - `lachen`
    - `lajoux-ju`
    - `lancy`
    - `landquart`
    - `langendorf`
    - `langenthal`
    - `langnau`
    - `langnau-im-emmental`
    - `langrickenbach`
    - `lantsch-lenz`
    - `lauerz`
    - `laufen-uhwiesen`
    - `laufenburg`
    - `lausanne`
    - `lauterbrunnen`
    - `lauwil`
    - `le-bemont-ju`
    - `le-grand-saconnex`
    - `le-landeron`
    - `le-locle`
    - `le-mont-sur-lausanne`
    - `le-noirmont`
    - `lengnau-be`
    - `lengwil`
    - `les-bois`
    - `les-breuleux`
    - `les-enfers`
    - `les-genevez-ju`
    - `les-ponts-de-martel`
    - `leuggern`
    - `leutwil`
    - `lichtensteig`
    - `liedertswil`
    - `liestal`
    - `lignieres`
    - `lindau`
    - `locarno`
    - `lommis`
    - `lommiswil`
    - `lostallo`
    - `lostorf`
    - `loveresse`
    - `lucens`
    - `luetisburg`
    - `luetzelflueh`
    - `lufingen`
    - `lungern`
    - `luterbach`
    - `lutry`
    - `lutzenberg`
    - `luzein`
    - `luzern`
    - `lyss`
    - `madiswil`
    - `madulain`
    - `maegenwil`
    - `maennedorf`
    - `maerstetten`
    - `maienfeld`
    - `malans`
    - `malters`
    - `mammern`
    - `manno`
    - `marbach-sg`
    - `marly`
    - `marthalen`
    - `martigny`
    - `masein`
    - `massongex`
    - `matran`
    - `mattstetten`
    - `matzingen`
    - `maur`
    - `meggen`
    - `meierskappel`
    - `meikirch`
    - `meilen`
    - `meisterschwanden`
    - `mellingen`
    - `mels`
    - `mendrisio`
    - `menziken`
    - `menzingen`
    - `merenschwand`
    - `mesocco`
    - `meyriez`
    - `milvignes`
    - `misery-courtion`
    - `moehlin`
    - `moenchaltorf`
    - `moenthal`
    - `moeriken-wildegg`
    - `moerschwil`
    - `mont-tramelan`
    - `mont-vully`
    - `montfaucon`
    - `monthey`
    - `montreux`
    - `moosseedorf`
    - `morbio-inferiore`
    - `morges`
    - `morlon`
    - `morschach`
    - `mosnang`
    - `moudon`
    - `moutier`
    - `muellheim`
    - `muelligen`
    - `muenchenbuchsee`
    - `muenchenstein`
    - `muenchenwiler`
    - `muenchwilen-ag`
    - `muenchwilen-tg`
    - `muensingen`
    - `muensterlingen`
    - `muhen`
    - `mumpf`
    - `muntelier`
    - `muntogna-da-schons`
    - `muolen`
    - `muotathal`
    - `muralto`
    - `murgenthal`
    - `muri-bei-bern`
    - `muriaux`
    - `murten`
    - `muttenz`
    - `naters`
    - `neckertal`
    - `neerach`
    - `neftenbach`
    - `nesslau`
    - `neuendorf`
    - `neuenegg`
    - `neuenhof`
    - `neuheim`
    - `neunforn`
    - `nidau`
    - `niederbueren`
    - `niederdorf`
    - `niederglatt`
    - `niedergoesgen`
    - `niederhasli`
    - `niederhelfenschwil`
    - `niederlenz`
    - `niederrohrdorf`
    - `niederweningen`
    - `nods`
    - `novazzano`
    - `nuerensdorf`
    - `nusshof`
    - `nyon`
    - `oberaegeri`
    - `oberbueren`
    - `oberdiessbach`
    - `oberdorf-bl`
    - `oberdorf-nw`
    - `oberembrach`
    - `oberengstringen`
    - `oberentfelden`
    - `obergoesgen`
    - `oberhallau`
    - `oberhofen-be`
    - `oberiberg`
    - `oberkirch`
    - `oberkulm`
    - `oberlunkhofen`
    - `obermumpf`
    - `oberrieden`
    - `oberriet`
    - `oberrohrdorf`
    - `obersiggenthal`
    - `oberuzwil`
    - `oberweningen`
    - `oberwil-bl`
    - `obfelden`
    - `oensingen`
    - `oeschgen`
    - `oetwil-an-der-limmat`
    - `oftringen`
    - `olsberg`
    - `olten`
    - `oltingen`
    - `onex`
    - `opfikon`
    - `orbe`
    - `orvin`
    - `ossingen`
    - `ostermundigen`
    - `othmarsingen`
    - `payerne`
    - `penthalaz`
    - `perrefitte`
    - `personico`
    - `pery-la-heutte`
    - `petit-val`
    - `pfaefers`
    - `pfaeffikon`
    - `pfeffingen`
    - `pfungen`
    - `pfyn`
    - `pierrafortscha`
    - `pieterlen`
    - `plaffeien`
    - `plan-les-ouates`
    - `plasselb`
    - `plateau-de-diesse`
    - `pollegio`
    - `pont-la-ville`
    - `pontresina`
    - `porrentruy`
    - `port`
    - `pratteln`
    - `preverenges`
    - `prez`
    - `prilly`
    - `quarten`
    - `quinto`
    - `rain`
    - `ramsen`
    - `raperswilen`
    - `rapperswil`
    - `rapperswil-jona`
    - `realp`
    - `rebevelier`
    - `rebstein`
    - `recherswil`
    - `rechthalten`
    - `regensdorf`
    - `rehetobel`
    - `reichenburg`
    - `reigoldswil`
    - `reinach-ag`
    - `remetschwil`
    - `renan`
    - `renens`
    - `rhaezuens`
    - `rheinau`
    - `rheineck`
    - `rheinfelden`
    - `rheinwald`
    - `richterswil`
    - `rickenbach-bl`
    - `rickenbach-so`
    - `rickenbach-tg`
    - `rickenbach-zh`
    - `riddes`
    - `ried-bei-kerzers`
    - `riehen`
    - `rifferswil`
    - `riggisberg`
    - `ringgenberg`
    - `risch`
    - `riviera`
    - `rochefort`
    - `roches-be`
    - `roggwil-be`
    - `roggwil-tg`
    - `rolle`
    - `romanshorn`
    - `romont-be`
    - `romont-fr`
    - `rongellen`
    - `root`
    - `rorbas`
    - `rorschach`
    - `rorschacherberg`
    - `rossa`
    - `rothenbrunnen`
    - `rothenburg`
    - `rothenfluh`
    - `rothenthurm`
    - `rothrist`
    - `rottenschwil`
    - `roveredo-gr`
    - `rueegsau`
    - `ruemlang`
    - `rueschlikon`
    - `ruethi-sg`
    - `rueti-zh`
    - `rumendingen`
    - `rupperswil`
    - `russikon`
    - `ruswil`
    - `s-chanf`
    - `sachseln`
    - `safenwil`
    - `safiental`
    - `saicourt`
    - `saint-aubin-fr`
    - `saint-brais`
    - `saint-leonard`
    - `saint-maurice`
    - `saint-sulpice-vd`
    - `salenstein`
    - `salmsach`
    - `samedan`
    - `samnaun`
    - `san-vittore`
    - `santa-maria-in-calanca`
    - `sargans`
    - `sarmenstorf`
    - `sarnen`
    - `sattel`
    - `sauge`
    - `saxon`
    - `schaffhausen`
    - `schafisheim`
    - `scharans`
    - `schattdorf`
    - `schelten`
    - `schiers`
    - `schlatt-tg`
    - `schlatt-zh`
    - `schleinikon`
    - `schlierbach`
    - `schlieren`
    - `schlossrued`
    - `schluein`
    - `schmerikon`
    - `schmiedrued`
    - `schmitten-fr`
    - `schmitten-gr`
    - `schneisingen`
    - `schoefflisdorf`
    - `schoenenbuch`
    - `schoenengrund`
    - `schoenenwerd`
    - `schoenholzerswilen`
    - `schuebelbach`
    - `schuepfen`
    - `schwarzenberg`
    - `schwarzenburg`
    - `schwellbrunn`
    - `schwerzenbach`
    - `schwyz`
    - `seedorf-ur`
    - `seegraeben`
    - `seelisberg`
    - `seengen`
    - `seewis-im-praettigau`
    - `seltisberg`
    - `sennwald`
    - `seon`
    - `serravalle`
    - `seuzach`
    - `sevelen`
    - `sierre`
    - `signau`
    - `sigriswil`
    - `silenen`
    - `sils-im-domleschg`
    - `sils-im-engadin`
    - `silvaplana`
    - `sins`
    - `sirnach`
    - `siselen`
    - `sisikon`
    - `sissach`
    - `soazza`
    - `solothurn`
    - `sommeri`
    - `sonceboz-sombeval`
    - `sonvilier`
    - `sorengo`
    - `sorens`
    - `sorvilier`
    - `soubey`
    - `speicher`
    - `spiez`
    - `spiringen`
    - `spreitenbach`
    - `st-margrethen`
    - `st-moritz`
    - `st-silvester`
    - `stabio`
    - `stadel`
    - `staefa`
    - `staffelbach`
    - `stallikon`
    - `stammheim`
    - `stans`
    - `stansstad`
    - `starrkirch-wil`
    - `staufen`
    - `steckborn`
    - `steffisburg`
    - `stein-am-rhein`
    - `stein-ar`
    - `steinach`
    - `steinen`
    - `steinerberg`
    - `steinhausen`
    - `steinmaur`
    - `stetten-ag`
    - `stettfurt`
    - `stettlen`
    - `stgallen`
    - `strengelbach`
    - `studen`
    - `subingen`
    - `sufers`
    - `suhr`
    - `sulgen`
    - `sumiswald`
    - `sumvitg`
    - `sursee`
    - `surses`
    - `taegerig`
    - `taegerwilen`
    - `tafers`
    - `tamins`
    - `tavannes`
    - `tecknau`
    - `tegerfelden`
    - `tenniken`
    - `tentlingen`
    - `teufen`
    - `thal`
    - `thalheim-an-der-thur`
    - `thalwil`
    - `thayngen`
    - `thierachern`
    - `thuernen`
    - `thun`
    - `thundorf`
    - `thunstetten`
    - `thusis`
    - `titterten`
    - `tobel-taegerschen`
    - `toffen`
    - `torricella-taverne`
    - `tramelan`
    - `treiten`
    - `triengen`
    - `trimbach`
    - `trimmis`
    - `trin`
    - `trogen`
    - `truellikon`
    - `truttikon`
    - `tschappina`
    - `tuebach`
    - `tuggen`
    - `tujetsch`
    - `turbenthal`
    - `udligenswil`
    - `ueberstorf`
    - `uerkheim`
    - `uesslingen-buch`
    - `uetendorf`
    - `uetikon`
    - `uezwil`
    - `uitikon`
    - `unteraegeri`
    - `untereggen`
    - `unterengstringen`
    - `unterentfelden`
    - `unterkulm`
    - `unterlunkhofen`
    - `unterschaechen`
    - `unterseen`
    - `urdorf`
    - `urmein`
    - `urnaesch`
    - `urtenen-schoenbuehl`
    - `uster`
    - `uttwil`
    - `uzwil`
    - `val-de-charmey`
    - `val-de-travers`
    - `val-mara`
    - `val-terbi`
    - `valbirse`
    - `vallon`
    - `vaulruz`
    - `vaz-obervaz`
    - `vechigen`
    - `veltheim`
    - `vernayaz`
    - `vernier`
    - `verossaz`
    - `versoix`
    - `vevey`
    - `vezia`
    - `villars-sur-glane`
    - `villeret`
    - `villigen`
    - `villmergen`
    - `villorsonnens`
    - `vilters-wangs`
    - `visperterminen`
    - `vitznau`
    - `volken`
    - `volketswil`
    - `vordemwald`
    - `waedenswil`
    - `waeldi`
    - `waengi`
    - `wagenhausen`
    - `walchwil`
    - `wald-ar`
    - `wald-zh`
    - `waldenburg`
    - `waldkirch`
    - `waldstatt`
    - `walenstadt`
    - `wallbach`
    - `wallisellen`
    - `waltenschwil`
    - `wangen-bei-olten`
    - `wangen-bruttisellen`
    - `wangen-sz`
    - `wartau`
    - `warth-weiningen`
    - `wassen`
    - `wattwil`
    - `wegenstetten`
    - `weggis`
    - `weiach`
    - `weinfelden`
    - `weiningen-zh`
    - `wengi`
    - `wenslingen`
    - `wettingen`
    - `wettswil`
    - `wetzikon`
    - `widen`
    - `widnau`
    - `wiesendangen`
    - `wiggiswil`
    - `wigoltingen`
    - `wil-sg`
    - `wil-zh`
    - `wilchingen`
    - `wildhaus-alt-st-johann`
    - `wilen-tg`
    - `wileroltigen`
    - `wiliberg`
    - `willadingen`
    - `willisau`
    - `windisch`
    - `winkel`
    - `wintersingen`
    - `winterthur`
    - `wittenbach`
    - `wittinsburg`
    - `wittnau`
    - `wohlen-ag`
    - `wohlen-be`
    - `wohlenschwil`
    - `wolfenschiessen`
    - `wolfhalden`
    - `wolfwil`
    - `wollerau`
    - `worb`
    - `wuerenlingen`
    - `wuerenlos`
    - `wuppenau`
    - `wynigen`
    - `zeiningen`
    - `zell`
    - `zetzwil`
    - `zihlschlacht-sitterdorf`
    - `zillis-reischen`
    - `zofingen`
    - `zollikofen`
    - `zollikon`
    - `zuchwil`
    - `zufikon`
    - `zug`
    - `zunzgen`
    - `zuoz`
    - `zurich`
    - `zurzach`
    - `zuzwil-be`
    - `zuzwil-sg`
    - `zweisimmen`
    - `zwingen`
2. `zip`, sometimes a zip code is given
    - `8038`
3. `area`, an area within a region that has the same schedule, this could be a street, a part of town etc.
    - `A`, `B`, `C`
    - leave empty (`""`) if this is not applicable
4. `station`, if the collection only happens at a specific station
    - This is for special cases like the CargoTran
    - Leave empty if unsure
5. `waste_type`, the type of waste collection
    - `bulky_goods`
    - `cardboard`
    - `cargotram`
    - `chipping_service`
    - `etram`
    - `glass`
    - `incombustibles`
    - `metal`
    - `organic`
    - `paper`
    - `special`
    - `textile`
    - `waste`
6. `col_date`, date of the collection
    - ISO 8601 date, YYYY-MM-DD

### Station

The collection stations must be available as CSV with the following structure:

1. `region`
    - `aadorf`
    - `aarau`
    - `aarburg`
    - `aarwangen`
    - `adelboden`
    - `adligenswil`
    - `adliswil`
    - `aefligen`
    - `aesch-bl`
    - `aesch-zh`
    - `affoltern-am-albis`
    - `alberswil`
    - `alpnach`
    - `alpthal`
    - `altdorf-ur`
    - `altendorf`
    - `altikon`
    - `altstaetten`
    - `ammerswil`
    - `andeer`
    - `andermatt`
    - `andwil`
    - `anwil`
    - `appenzell`
    - `arni-ag`
    - `attinghausen`
    - `au-sg`
    - `aubonne`
    - `auenstein`
    - `avenches`
    - `avry`
    - `baar`
    - `bachs`
    - `bad-ragaz`
    - `baden`
    - `baeriswil`
    - `baetterkinden`
    - `balgach`
    - `ballwil`
    - `basel`
    - `bassersdorf`
    - `bauma`
    - `beckenried`
    - `beinwil-ag`
    - `beinwil-am-see`
    - `bellikon`
    - `belp`
    - `belprahon`
    - `benken-sg`
    - `bennwil`
    - `berg-sg`
    - `bergdietikon`
    - `berikon`
    - `bern`
    - `berneck`
    - `bettingen`
    - `bettlach`
    - `bettwiesen`
    - `bettwil`
    - `bever`
    - `bex`
    - `biberstein`
    - `bichelsee-balterswil`
    - `biel`
    - `bioggio`
    - `birmensdorf`
    - `birmenstorf`
    - `birr`
    - `birrwil`
    - `bissone`
    - `blauen`
    - `boesingen`
    - `bolligen`
    - `boniswil`
    - `bonstetten`
    - `bottenwil`
    - `boudry`
    - `bourg-en-lavaux`
    - `braunau`
    - `breil-brigels`
    - `breitenbach`
    - `bremgarten-ag`
    - `brislach`
    - `brot-plamboz`
    - `bruegg`
    - `brugg`
    - `bubikon`
    - `buch-am-irchel`
    - `buchberg`
    - `buchegg`
    - `buchrain`
    - `buchs-ag`
    - `buchs-sg`
    - `buchs-zh`
    - `buckten`
    - `buehler`
    - `buelach`
    - `buenzen`
    - `bueren-an-der-aare`
    - `buerglen-ur`
    - `bueron`
    - `buetschwil-ganterschwil`
    - `buettikon`
    - `bulle`
    - `buochs`
    - `burgdorf`
    - `buseno`
    - `bussigny`
    - `buttwil`
    - `buus`
    - `calanca`
    - `cama`
    - `carouge`
    - `castaneda`
    - `castel-san-pietro`
    - `cazis`
    - `celerina`
    - `cham`
    - `champoz`
    - `chardonne`
    - `chavannes-pres-renens`
    - `chene-bougeries`
    - `chiasso`
    - `chur`
    - `coldrerio`
    - `collombey-muraz`
    - `conters-im-praettigau`
    - `corcelles-be`
    - `corminboeuf`
    - `cormoret`
    - `corsier-sur-vevey`
    - `cottens-fr`
    - `courgevaux`
    - `courrendlin`
    - `courroux`
    - `court`
    - `courtedoux`
    - `courtelary`
    - `courtepin`
    - `courtetelle`
    - `cremines`
    - `cressier-fr`
    - `dachsen`
    - `daegerlen`
    - `daeniken`
    - `daenikon`
    - `daettlikon`
    - `dagmersellen`
    - `dallenwil`
    - `davos`
    - `degersheim`
    - `deisswil`
    - `deitingen`
    - `delemont`
    - `develier`
    - `diegten`
    - `dielsdorf`
    - `diepoldsau`
    - `dierikon`
    - `dietikon`
    - `dietlikon`
    - `dietwil`
    - `dinhard`
    - `dintikon`
    - `dittingen`
    - `domleschg`
    - `dornach`
    - `duebendorf`
    - `duedingen`
    - `duerrenaesch`
    - `duggingen`
    - `dulliken`
    - `ebikon`
    - `ebnat-kappel`
    - `echallens`
    - `echandens`
    - `echarlens`
    - `echichens`
    - `ecublens-vd`
    - `egerkingen`
    - `egg`
    - `eggenwil`
    - `eggersriet`
    - `eglisau`
    - `egliswil`
    - `egolzwil`
    - `ehrendingen`
    - `eichberg`
    - `einsiedeln`
    - `ellikon-an-der-thur`
    - `elsau`
    - `embrach`
    - `emmen`
    - `emmetten`
    - `endingen`
    - `engelberg`
    - `ennetbaden`
    - `ennetbuergen`
    - `ennetmoos`
    - `erlenbach`
    - `erlinsbach-ag`
    - `erlinsbach-so`
    - `ermensee`
    - `ersigen`
    - `erstfeld`
    - `eschenbach-sg`
    - `eschert`
    - `eschlikon`
    - `escholzmatt-marbach`
    - `etoy`
    - `ettiswil`
    - `evionnaz`
    - `faellanden`
    - `fahrwangen`
    - `falera`
    - `fehraltorf`
    - `felsberg`
    - `ferenbalm`
    - `feuerthalen`
    - `fideris`
    - `finsterhennen`
    - `fischbach-goeslikon`
    - `fischbach-lu`
    - `fischingen`
    - `fislisbach`
    - `flawil`
    - `flerden`
    - `flims`
    - `flueelen`
    - `flums`
    - `founex`
    - `fraeschels`
    - `fraubrunnen`
    - `freienbach`
    - `freienstein-teufen`
    - `fribourg`
    - `frutigen`
    - `fulenbach`
    - `gaechlingen`
    - `gais`
    - `gaiserwald`
    - `galgenen`
    - `gams`
    - `gansingen`
    - `gebenstorf`
    - `geneve`
    - `gerlafingen`
    - `geroldswil`
    - `geuensee`
    - `giffers`
    - `gimel`
    - `gipf-oberfrick`
    - `gisikon`
    - `giswil`
    - `givisiez`
    - `gland`
    - `glarus`
    - `glarus-nord`
    - `glarus-sued`
    - `glattfelden`
    - `goeschenen`
    - `goldach`
    - `gommiswald`
    - `gontenschwil`
    - `gossau-sg`
    - `gossau-zh`
    - `grandval`
    - `grandvillard`
    - `granges-paccot`
    - `greifensee`
    - `greng`
    - `grindelwald`
    - `grolley-ponthaux`
    - `grono`
    - `grossaffoltern`
    - `grossdietwil`
    - `grosshoechstetten`
    - `grub-ar`
    - `grueningen`
    - `gunzgen`
    - `gurbrue`
    - `gurmels`
    - `gurtnellen`
    - `haefelfingen`
    - `haegendorf`
    - `haeggenschwil`
    - `haegglingen`
    - `hagenbuch`
    - `hallau`
    - `hallwil`
    - `haut-intyamon`
    - `heiden`
    - `heimberg`
    - `hellikon`
    - `hemmiken`
    - `henggart`
    - `hergiswil`
    - `hergiswil-lu`
    - `herisau`
    - `herrliberg`
    - `hildisrieden`
    - `hilterfingen`
    - `hindelbank`
    - `hinwil`
    - `hirschthal`
    - `hittnau`
    - `hochdorf`
    - `hochfelden`
    - `hoeri`
    - `hofstetten-flueh`
    - `holderbank-ag`
    - `hombrechtikon`
    - `horgen`
    - `horn`
    - `horw`
    - `hospental`
    - `huenenberg`
    - `huentwangen`
    - `hundwil`
    - `hunzenschwil`
    - `huttwil`
    - `iffwil`
    - `illnau-effretikon`
    - `ins`
    - `interlaken`
    - `inwil`
    - `isenthal`
    - `islisberg`
    - `ittigen`
    - `jegenstorf`
    - `jenaz`
    - `jonen`
    - `jonschwil`
    - `kaenerkinden`
    - `kaiseraugst`
    - `kallern`
    - `kallnach`
    - `kaltbrunn`
    - `kappel-am-albis`
    - `kappel-so`
    - `kehrsatz`
    - `kernenried`
    - `kerns`
    - `kerzers`
    - `kilchberg`
    - `kilchberg-bl`
    - `killwangen`
    - `kirchberg-be`
    - `kirchberg-sg`
    - `kirchlindach`
    - `kleinboesingen`
    - `klingnau`
    - `klosters`
    - `kloten`
    - `koblenz`
    - `koelliken`
    - `koeniz`
    - `konolfingen`
    - `koppigen`
    - `krauchthal`
    - `kriechenwil`
    - `kriens`
    - `kueblis`
    - `kuenten`
    - `kuesnacht`
    - `la-chaux-de-fonds`
    - `la-ferriere`
    - `la-neuveville`
    - `la-punt-chamues-ch`
    - `la-tour-de-peilz`
    - `laax`
    - `lachen`
    - `lajoux-ju`
    - `lancy`
    - `landquart`
    - `langendorf`
    - `langenthal`
    - `langnau`
    - `langnau-im-emmental`
    - `laufenburg`
    - `lausanne`
    - `lauterbrunnen`
    - `lauwil`
    - `le-bemont-ju`
    - `le-grand-saconnex`
    - `le-landeron`
    - `le-locle`
    - `le-mont-sur-lausanne`
    - `le-noirmont`
    - `lengnau-be`
    - `les-bois`
    - `les-breuleux`
    - `les-enfers`
    - `les-genevez-ju`
    - `les-ponts-de-martel`
    - `leuggern`
    - `leutwil`
    - `lichtensteig`
    - `liedertswil`
    - `liestal`
    - `lignieres`
    - `lindau`
    - `locarno`
    - `lommiswil`
    - `lostallo`
    - `lostorf`
    - `lucens`
    - `luetisburg`
    - `luetzelflueh`
    - `lufingen`
    - `lungern`
    - `luterbach`
    - `lutry`
    - `lutzenberg`
    - `luzein`
    - `luzern`
    - `lyss`
    - `madiswil`
    - `maegenwil`
    - `maennedorf`
    - `maienfeld`
    - `malans`
    - `malters`
    - `manno`
    - `marbach-sg`
    - `marly`
    - `martigny`
    - `masein`
    - `massongex`
    - `matran`
    - `mattstetten`
    - `maur`
    - `meggen`
    - `meierskappel`
    - `meikirch`
    - `meilen`
    - `meisterschwanden`
    - `mellingen`
    - `mels`
    - `mendrisio`
    - `menziken`
    - `menzingen`
    - `merenschwand`
    - `mesocco`
    - `meyriez`
    - `milvignes`
    - `misery-courtion`
    - `moehlin`
    - `moenchaltorf`
    - `moenthal`
    - `moeriken-wildegg`
    - `moerschwil`
    - `mont-tramelan`
    - `mont-vully`
    - `montfaucon`
    - `monthey`
    - `montreux`
    - `moosseedorf`
    - `morbio-inferiore`
    - `morges`
    - `morlon`
    - `mosnang`
    - `moudon`
    - `moutier`
    - `muelligen`
    - `muenchenbuchsee`
    - `muenchenstein`
    - `muenchenwiler`
    - `muenchwilen-ag`
    - `muenchwilen-tg`
    - `muensingen`
    - `muhen`
    - `mumpf`
    - `muntelier`
    - `muntogna-da-schons`
    - `muolen`
    - `muralto`
    - `murgenthal`
    - `muri-bei-bern`
    - `muriaux`
    - `murten`
    - `muttenz`
    - `naters`
    - `neckertal`
    - `neerach`
    - `neftenbach`
    - `nesslau`
    - `neuendorf`
    - `neuenegg`
    - `neuenhof`
    - `neuheim`
    - `nidau`
    - `niederbueren`
    - `niederdorf`
    - `niederglatt`
    - `niedergoesgen`
    - `niederhasli`
    - `niederhelfenschwil`
    - `niederlenz`
    - `niederrohrdorf`
    - `niederweningen`
    - `nods`
    - `novazzano`
    - `nuerensdorf`
    - `nusshof`
    - `nyon`
    - `oberaegeri`
    - `oberbueren`
    - `oberdiessbach`
    - `oberdorf-bl`
    - `oberdorf-nw`
    - `oberembrach`
    - `oberengstringen`
    - `oberentfelden`
    - `obergoesgen`
    - `oberhallau`
    - `oberhofen-be`
    - `oberiberg`
    - `oberkirch`
    - `oberkulm`
    - `oberlunkhofen`
    - `obermumpf`
    - `oberrieden`
    - `oberriet`
    - `oberrohrdorf`
    - `obersiggenthal`
    - `oberuzwil`
    - `oberweningen`
    - `oberwil-bl`
    - `obfelden`
    - `oensingen`
    - `oeschgen`
    - `oetwil-an-der-limmat`
    - `oftringen`
    - `olsberg`
    - `olten`
    - `oltingen`
    - `onex`
    - `opfikon`
    - `orbe`
    - `orvin`
    - `ossingen`
    - `ostermundigen`
    - `othmarsingen`
    - `payerne`
    - `perrefitte`
    - `pery-la-heutte`
    - `petit-val`
    - `pfaefers`
    - `pfaeffikon`
    - `pfeffingen`
    - `pfungen`
    - `pierrafortscha`
    - `pieterlen`
    - `plaffeien`
    - `plan-les-ouates`
    - `plasselb`
    - `pont-la-ville`
    - `pontresina`
    - `porrentruy`
    - `port`
    - `pratteln`
    - `preverenges`
    - `prez`
    - `prilly`
    - `quarten`
    - `rain`
    - `rapperswil`
    - `rapperswil-jona`
    - `realp`
    - `rebevelier`
    - `rebstein`
    - `recherswil`
    - `rechthalten`
    - `regensdorf`
    - `rehetobel`
    - `reichenburg`
    - `reigoldswil`
    - `reinach-ag`
    - `remetschwil`
    - `renan`
    - `renens`
    - `rheineck`
    - `rheinfelden`
    - `richterswil`
    - `rickenbach-bl`
    - `rickenbach-so`
    - `rickenbach-tg`
    - `rickenbach-zh`
    - `ried-bei-kerzers`
    - `riehen`
    - `rifferswil`
    - `riggisberg`
    - `ringgenberg`
    - `risch`
    - `riviera`
    - `rochefort`
    - `roches-be`
    - `roggwil-be`
    - `rolle`
    - `romont-be`
    - `romont-fr`
    - `root`
    - `rorbas`
    - `rorschach`
    - `rorschacherberg`
    - `rossa`
    - `rothenburg`
    - `rothenfluh`
    - `rothrist`
    - `rottenschwil`
    - `roveredo-gr`
    - `rueegsau`
    - `ruemlang`
    - `rueschlikon`
    - `ruethi-sg`
    - `rueti-zh`
    - `rupperswil`
    - `russikon`
    - `ruswil`
    - `s-chanf`
    - `sachseln`
    - `safenwil`
    - `safiental`
    - `saicourt`
    - `saint-aubin-fr`
    - `saint-brais`
    - `saint-maurice`
    - `saint-sulpice-vd`
    - `samnaun`
    - `san-vittore`
    - `santa-maria-in-calanca`
    - `sargans`
    - `sarmenstorf`
    - `sarnen`
    - `sauge`
    - `saxon`
    - `schaffhausen`
    - `schafisheim`
    - `scharans`
    - `schattdorf`
    - `schelten`
    - `schiers`
    - `schlatt-zh`
    - `schleinikon`
    - `schlierbach`
    - `schlieren`
    - `schlossrued`
    - `schluein`
    - `schmerikon`
    - `schmiedrued`
    - `schmitten-fr`
    - `schneisingen`
    - `schoefflisdorf`
    - `schoenenbuch`
    - `schoenengrund`
    - `schoenenwerd`
    - `schuebelbach`
    - `schuepfen`
    - `schwarzenberg`
    - `schwarzenburg`
    - `schwellbrunn`
    - `schwerzenbach`
    - `schwyz`
    - `seedorf-ur`
    - `seegraeben`
    - `seelisberg`
    - `seengen`
    - `seewis-im-praettigau`
    - `seltisberg`
    - `sennwald`
    - `seon`
    - `seuzach`
    - `sevelen`
    - `sierre`
    - `signau`
    - `sigriswil`
    - `silenen`
    - `sils-im-domleschg`
    - `sils-im-engadin`
    - `silvaplana`
    - `sins`
    - `sirnach`
    - `siselen`
    - `sisikon`
    - `sissach`
    - `soazza`
    - `solothurn`
    - `sonceboz-sombeval`
    - `sonvilier`
    - `sorengo`
    - `sorens`
    - `sorvilier`
    - `soubey`
    - `speicher`
    - `spiez`
    - `spiringen`
    - `spreitenbach`
    - `st-margrethen`
    - `st-moritz`
    - `st-silvester`
    - `stabio`
    - `stadel`
    - `staefa`
    - `staffelbach`
    - `stallikon`
    - `stammheim`
    - `stans`
    - `stansstad`
    - `starrkirch-wil`
    - `staufen`
    - `steffisburg`
    - `stein-ar`
    - `steinach`
    - `steinhausen`
    - `steinmaur`
    - `stetten-ag`
    - `stettlen`
    - `stgallen`
    - `strengelbach`
    - `studen`
    - `subingen`
    - `suhr`
    - `sumiswald`
    - `sumvitg`
    - `sursee`
    - `taegerig`
    - `tafers`
    - `tavannes`
    - `tecknau`
    - `tegerfelden`
    - `tenniken`
    - `tentlingen`
    - `teufen`
    - `thal`
    - `thalwil`
    - `thayngen`
    - `thierachern`
    - `thuernen`
    - `thun`
    - `thunstetten`
    - `thusis`
    - `titterten`
    - `tobel-taegerschen`
    - `toffen`
    - `tramelan`
    - `treiten`
    - `triengen`
    - `trimbach`
    - `trimmis`
    - `trogen`
    - `truellikon`
    - `tuebach`
    - `tuggen`
    - `tujetsch`
    - `turbenthal`
    - `udligenswil`
    - `ueberstorf`
    - `uerkheim`
    - `uetendorf`
    - `uetikon`
    - `uezwil`
    - `uitikon`
    - `unteraegeri`
    - `untereggen`
    - `unterengstringen`
    - `unterentfelden`
    - `unterkulm`
    - `unterlunkhofen`
    - `unterschaechen`
    - `unterseen`
    - `urdorf`
    - `urnaesch`
    - `urtenen-schoenbuehl`
    - `uster`
    - `uzwil`
    - `val-de-charmey`
    - `val-de-travers`
    - `val-mara`
    - `val-terbi`
    - `valbirse`
    - `vallon`
    - `vaulruz`
    - `vaz-obervaz`
    - `vechigen`
    - `veltheim`
    - `vernier`
    - `verossaz`
    - `versoix`
    - `vevey`
    - `vezia`
    - `villars-sur-glane`
    - `villeret`
    - `villigen`
    - `villmergen`
    - `villorsonnens`
    - `vilters-wangs`
    - `visperterminen`
    - `vitznau`
    - `volken`
    - `volketswil`
    - `vordemwald`
    - `waedenswil`
    - `waengi`
    - `walchwil`
    - `wald-ar`
    - `wald-zh`
    - `waldenburg`
    - `waldkirch`
    - `waldstatt`
    - `walenstadt`
    - `wallbach`
    - `wallisellen`
    - `waltenschwil`
    - `wangen-bei-olten`
    - `wangen-bruttisellen`
    - `wangen-sz`
    - `wartau`
    - `wassen`
    - `wattwil`
    - `wegenstetten`
    - `weggis`
    - `weiach`
    - `weiningen-zh`
    - `wengi`
    - `wenslingen`
    - `wettingen`
    - `wettswil`
    - `wetzikon`
    - `widen`
    - `widnau`
    - `wiesendangen`
    - `wiggiswil`
    - `wil-sg`
    - `wil-zh`
    - `wilchingen`
    - `wildhaus-alt-st-johann`
    - `wilen-tg`
    - `wiliberg`
    - `willisau`
    - `windisch`
    - `winkel`
    - `wintersingen`
    - `winterthur`
    - `wittenbach`
    - `wittinsburg`
    - `wittnau`
    - `wohlen-ag`
    - `wohlen-be`
    - `wohlenschwil`
    - `wolfenschiessen`
    - `wolfhalden`
    - `wolfwil`
    - `wollerau`
    - `worb`
    - `wuerenlingen`
    - `wuerenlos`
    - `wuppenau`
    - `wynigen`
    - `zeiningen`
    - `zell`
    - `zetzwil`
    - `zofingen`
    - `zollikofen`
    - `zollikon`
    - `zuchwil`
    - `zufikon`
    - `zug`
    - `zunzgen`
    - `zurich`
    - `zurzach`
    - `zuzwil-be`
    - `zuzwil-sg`
    - `zweisimmen`
    - `zwingen`
2. `zip`, zip code where the station is located
    - `8815`
3. `name`
    - name of the station + address if necessary
4. `oil`
    - `true`
    - `false`
5. `metal`
    - `true`
    - `false`
6. `glass`
    - `true`
    - `false`
7. `textile`
    - `true`
    - `false`
8. Further types: `cans` (aluminium, tinplate), `scrap_metal`, `paper`, `cardboard`, `organic`, `pet`, `batteries`, `plastic`
    - `true`
    - `false`, only if the source rules it out or has a complete list of the accepted materials
    - empty (or no such column): unknown
9. `description`

`metal` is the umbrella term of `cans` and `scrap_metal`: it is `true` if one of them is `true`.


## Municipalities

### Zurich

The source files of the City of Zurich are [published on their Open Data Portal](https://data.stadt-zuerich.ch/dataset?tags=entsorgung).
The files from the City of Zurich are appended to the corresponding CSV.

Use `zurich.py` to download the data.

The collection stations come from the geodataset [Sammelstelle](https://data.stadt-zuerich.ch/dataset/geo_sammelstelle) (attributes described on [geocat.ch](https://www.geocat.ch/geonetwork/srv/ger/catalog.search#/metadata/da0108f9-d3b8-48cb-9e22-a85fb7dd17d6)): `name` (e.g. `Idaplatz 4 WST 33 UFC`, `adresse` if empty) is used as name, `plz` as zip, `glas`, `metall`, `oel` and `textilien` are `X` if the container is available.
`zurich.py` loads the WFS layer `poi_sammelstelle_view` as GeoJSON and falls back to the GeoJSON download.

### Bern

Entsorgung + Recycling Stadt Bern publishes the collection dates per address via [bernentsorgung.glue.ch](https://bernentsorgung.glue.ch/erb/web/index) (embedded on [bern.ch](https://www.bern.ch/themen/abfall/abfuhrdaten)).
`searchAddress?query=` returns the addresses (with key and zone) for a prefix (at most 20 hits), `ical?key=` an ICS with weekly rules (`RRULE`) and the cancelled dates (`EXDATE`, holidays, Zibelemärit).

`bern.py` enumerates all addresses by prefix search, loads one ICS per zone (all addresses of a zone have the same rules) and writes the calendar per zone (`area` = zone) plus the mapping street -> zone (`cache: areas`, as for `luzern`).
Streets in several zones are split by house numbers (e.g. `Freiburgstrasse 164-176 gerade`).
The zones correspond to the district A/B/C (household waste, paper) and the day of the green waste collection (1-5) of the [Entsorgungskalender](https://www.bern.ch/themen/abfall/abfuhrdaten).
Addresses with a collection point for household waste (marked ■ or ■ ○ in the street directory) have their own zones without household waste (and paper): for them `bern.py` adds the small combustible bulky goods (`bulky_goods`) on the household waste days of the district.
bern.ch blocks automated requests, the script only uses glue.ch.

The stations are taken from the [list of Sammelstellen](https://www.bern.ch/themen/abfall/sammelstellen/sammelstellen-standorte) (glass, cans/aluminium/small metal), the coordinates from the [Google My Maps](https://www.google.com/maps/d/viewer?mid=1x-zeXNE7nGW9XqUnf80sYD40SLBh6fM) of the city and the zip codes from the swisstopo Ortschaftenverzeichnis. Oil and textiles are not listed.

### Biel/Bienne

The city of Biel publishes one public Google calendar per collection district (Kreis 1-4), linked on the pages «Abfuhrdaten Kreis 1-4» of the [Abfall page](https://www.biel-bienne.ch/de/abfall.html/34).
The calendars contain yearly series (`RRULE`) with the holidays as exceptions (`EXDATE`); the dates of 2027 match the [Abfuhrplan 2027](https://www.biel-bienne.ch/public/upload/assets/41909/Abfuhrplan%20Stadt%20Biel%202027.pdf) (PDF), which also contains the street directory per district.
The script [`biel.py`](https://github.com/metaodi/openerz/blob/main/csv/biel/biel.py) reads the four calendars (`area` = Kreis). Paper and cardboard are collected together, small bulky goods with the household waste. The monthly glass collection is included as `glass`.
biel-bienne.ch blocks automated requests (403), the calendar URLs are therefore fixed in the script.

The stations are taken from [recycling-map.ch](https://recycling-map.ch/) with the script `biel_stationen.py` (run manually). The list is incomplete (4 places), the Quartiersammelstellen of the city are missing.

### Basel

The source file of Basel are published in their [Open Data Portal](https://data.bs.ch/explore/dataset/100096/).
The file from Basel is append to the corresponding CSV.

You can use `basel.py` to download the latest version.

The dates of a new year are often published on the [website](https://www.bs.ch/themen/umwelt-und-bauen/abfall-und-sauberkeit/abfallabfuhr#abfuhrplaene) (one PDF per zone) before they are part of the dataset.
For years without any entry in the dataset, `basel.py` therefore reads the PDFs (`openerzpy/parse/parse_basel.py`, zone `G-UF` is called `GUF` in the dataset).
As soon as the dataset contains the year, it is used again. Paper and cardboard are collected on the same days and are both listed as `paper`, as in the dataset.

The stations are taken from the [Recyclingstationen dataset](https://data.bs.ch/explore/dataset/100027/), the stations of Riehen and Bettingen are part of their own regions.

### Riehen and Bettingen

The Werkhof of Riehen collects the waste of Riehen and Bettingen. Riehen is split into two areas (`1` and `2`), Bettingen belongs to area 2 of Riehen.
Riehen publishes an ICS file per year and area on its [website](https://www.riehen.ch/abfallwirtschaft/abfallkalender/) (`Abfallkalender-<year>-Zone-<area>.ics`).
The collections are recurring events, moved collections (e.g. on public holidays) are exceptions of these events, sometimes without a summary.
Bulky goods are collected together with the household waste, cardboard together with paper.
The script `riehen.py` generates the CSVs of both regions, calendars of past years that are no longer published are kept from the cache.

The stations are maintained manually in `riehen_stationen.csv` and `bettingen_stationen.csv`, based on the [Recyclingstationen](https://data.bs.ch/explore/dataset/100027/) and [Entsorgungsstellen](https://data.bs.ch/explore/dataset/100021/) of the Open Data Portal Basel-Stadt, the Abfallinfo of Riehen and the [waste page of Bettingen](https://www.bs.ch/bettingen/leben-und-mobilitaet/abfall).

### St. Gallen

The source file of St. Gallen ist publihsed on their [Open Data Portal](https://daten.stadt.sg.ch/explore/dataset/abfuhrdaten-stadt-stgallen/).

Use `stgallen.py` to download the latest version

### District Horgen

All municipalities in the district of Horgen are using the same web application to publish the waste collection calendar.
Therefore a single script called `zimmerberg.py` can be used to download the files of the following municipalities:

- Adliswil
- Horgen
- Kilchberg
- Langnau
- Oberrieden
- Richterswil
- Rüschlikon
- Thalwil
- Wädenswil

Unterengstringen (district of Dietikon) uses the same platform ([entsorglos.swiss](https://unterengstringen.entsorglos.swiss/calendar.ics)), so it is part of `zimmerberg.py` as well.
Entries «Hauptsammelstelle geöffnet» (opening hours of the main collection point) are ignored.

### Uster

Uster publishes part of their waste calendar as ICS file, but normal waste and organic have a simple rule (weekly on weekday X in area Z).
Therefore all dates must be checked for holidays.

This requires some manual work.
The script to generate the CSV is `uster.py`

### Wangen-Brüttisellen

Wangen-Brüttisellen doesnt expose any machine readable format. The CSV is generated from the config file [wangen-bruttisellen.yml](https://github.com/metaodi/openerz/blob/main/config/regions/wangen-bruttisellen.yml).

The information is taken from the [Abfallkalender of the municipality](https://www.wangen-bruettisellen.ch/_rte/thema2/58526) (PDF with a yearly overview, e.g. [2026](https://www.wangen-bruettisellen.ch/reglemente/596390))

### Dübendorf

Since 2027 Dübendorf no longer publishes ICS files. The collection dates are scraped from the [table on their website](https://www.duebendorf.ch/abfall) (areas = "Tour 1" to "Tour 4").
The table only contains dates from today on, older dates are kept from the cache.
The dates of the chipping service (Häckselaktion) are taken from the [Entsorgungskalender (PDF)](https://www.duebendorf.ch/dienstleistungen/133735), the Öki-Bus is generated from the config file [duebendorf.yml](https://github.com/metaodi/openerz/blob/main/config/regions/duebendorf.yml).
The stations are [published](https://www.duebendorf.ch/abfallorte) as well.

### Canton of Valais

All four are maintained as rules in the config files:
Naters ([`naters.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/naters.yml)) based on the [Abfallkalender 2027](https://www.naters.ch/wp-content/uploads/2026/11/naters_abfallkalender2027.pdf) (PDF, monthly grid with symbols: waste on Tuesday and Friday, kitchen and garden waste on Thursday, paper on six dates), stations from the back page of the calendar (without addresses).
Visperterminen ([`visperterminen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/visperterminen.yml)) based on the [Abfallkalender 2027](https://a.storyblok.com/f/156116/x/ae4b3f9060/abfallkalender-2027.pdf) (waste and bulky goods on Wednesday, garden waste on Fridays from April to October, hazardous waste once a year), stations from the same PDF.
Both belong to the association [REVO](https://revo.ch/verbandsgemeinden), which lists the waste collection day and the waste calendar (PDF) of about 60 municipalities of Upper Valais; further municipalities can follow once their calendars of the new year are published.
Monthey ([`monthey.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/monthey.yml)) based on the [Calendrier des ramassages 2027](https://www.monthey.ch/data/dataimages/Upload/_Pratique/Dechets/Calendrier_2027_MontheyDechet.pdf) on [monthey.ch/dechets](https://www.monthey.ch/dechets): only paper and cardboard (1st and 3rd Thursday), household waste goes into underground containers (moloks) without collection days; stations from the list of the écopoints.
Saint-Maurice ([`saint-maurice.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/saint-maurice.yml)) based on the rules of the [waste page](https://www.st-maurice.ch/fr/pratique/gestion-des-dechets-109/) (no calendar is published): waste on Tuesday west of the railway (shifted to Wednesday on holidays) and on Friday east of the railway (moved to Thursday), stations from the four écopoints.

Further municipalities of Lower Valais only publish rules on their websites, the dates of 2027 are derived from them (to be checked against a calendar once one is published):
Evionnaz ([waste page](https://www.evionnaz.ch/fr/dechets-38.html): waste on Friday, Thursday on holidays), Massongex ([waste page](https://www.massongex.ch/infos-pratiques/gestion-des-dechets/): waste on Wednesday in Massongex and Monday in Daviaz, paper on the 1st Thursday), Riddes ([waste page](https://riddes.ch/fr/dechets), Megaphone, only readable with JavaScript: waste on Monday, the six paper collections of 2027 are not yet published), Vernayaz ([door-to-door collection](https://www.vernayaz.ch/fr/ramassages-porte-a-porte-fp99561): waste on Thursday, Wednesday on holidays) and Vérossaz ([practical information](https://verossaz.ch/pratique1.php): waste on Monday, Tuesday on holidays).
In Collombey-Muraz ([paper collection](https://www.collombey-muraz.ch/commune/collecte-papier-1921.html), 1st and 3rd Wednesday), Saint-Léonard ([waste page](https://st-leonard.ch/pratique/infos-utiles/gestion-des-dechets/), 1st Wednesday), Saxon ([waste page](https://www.saxon.ch/collecte-des-dechets/), 1st Monday, flyer of the year) and Sierre ([paper and cardboard](https://www.sierre.ch/vie-quotidienne/dechets/jeter-ou-et-quoi/ramassage-papiers-et-cartons/), 1st Wednesday, Christmas trees on the first Thursday after 6 January) the household waste goes into underground containers (moloks), only paper and cardboard are collected door to door.
The stations come from the lists of the municipalities or from [recycling-map.ch](https://recycling-map.ch) (Massongex, Saxon, Sierre).

### Canton of Ticino

Most municipalities of Ticino have no door-to-door collection of household waste (underground containers, ecopoints and ecocentres), only green waste, paper or bulky goods are collected at the door.
The first municipalities are maintained as rules with explicit dates for 2027:
Bioggio ([Calendario ecologico 2027](https://www.bioggio.ch/Calendario-ecologico-2027-88e68f00?i=1): green waste every second Tuesday, special waste, ecopoints as stations),
Castel San Pietro ([Informativa 2027](https://www.castelsanpietro.ch/Riorganizzazione-rifiuti-ingombranti-e-scarti-vegetali-Calendario-2027-2cf1cb00): paper on six Saturdays, special waste, recycling points),
Coldrerio ([Calendario ecologico 2027](https://www.coldrerio.ch/Calendario-ecologico-2027-f120f300): household waste on Monday and Thursday, green waste, special waste, ecocentre),
Manno ([Calendario rifiuti 2027](https://www.manno.ch/dam/jcr:a7366feb-86a4-4c30-866a-881eb4cc6112/Calendario-20rifiuti-202027.pdf): paper and green waste on Tuesdays, bulky goods),
Sorengo ([Calendario ecologico 2027](https://www.sorengo.ch/Calendario-ecologico-2027-da89e800?i=1): green waste, bulky goods, second-hand exchange, special waste, ecocentre) and
Torricella-Taverne (green waste and bulky goods from the iCalendar export of the events on the website, e.g. [`?method=ical&id=33780`](https://www.torricella-taverne.ch/?method=ical&id=33780)).
Further municipalities are maintained as rules from the rule texts of their websites:
Novazzano ([waste page](https://www.novazzano.ch/gestione-rifiuti/): household waste on Tuesday and Friday, the day before on holidays, ecocentre),
Stabio ([changes from 1 January 2027](https://www.stabio.ch/servizi/ambiente-e-territorio/gestione-rifiuti): household waste on Tuesday, green waste on Monday from March to June and September to November, holiday rules from the calendar of 2026, ecocentre),
Val Mara ([household waste](https://www.valmara.ch/Rifiuti-solidi-urbani): areas `Maroggia` and `Melano`, no collection on holidays, special waste) and
Vezia ([waste page](https://www.vezia.ch/Eliminazione-rifiuti-85065000): only the two collections of bulky goods, ecocentre Breganzona).
The 13 municipalities of the [CNU Biasca e Valli](https://www.cnu.ch/Raccolta-RSU-db0a4400) (Acquarossa, Airolo, Bedretto, Biasca, Blenio, Dalpe, Faido, Giornico, Personico, Pollegio, Quinto, Riviera, Serravalle) are maintained as rules from the summer and winter plan of the household waste collection (weekdays per village as areas, summer service 7 June to 27 August 2027, no collection on holidays; in Biasca shifted as in its calendar of 2026); paper is missing (plan of 2027 not yet published).
The research of all 100 municipalities of Ticino is in `research/gemeinden.csv`.

### Meilen and Küsnacht ZH

Meilen is maintained as rules in the config file [`meilen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/meilen.yml), based on the [Abfallkalender 2027](https://www.meilen.ch/_doc/7422280) (graphical PDF, the collection days are only marked by colours: waste and bulky goods every Tuesday, organic waste on Mondays, paper on Saturdays, cardboard on Fridays, metal and the mobile hazardous waste collection). The table on [/abfall](https://www.meilen.ch/abfall) (i-web) only contains the current year. The stations are taken from [/abfallorte](https://www.meilen.ch/abfallorte).
Küsnacht ZH is maintained as rules in [`kuesnacht.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/kuesnacht.yml), based on the [Abfallkalender 2027](https://www.kuesnacht.ch/public/upload/assets/22349/Abfallkalender%202027.pdf?fp=1) (PDF, yearly overview with symbols per day: waste and bulky goods every Tuesday and Friday, organic waste, paper, cardboard and the mobile hazardous waste collection); the stations are taken from the first page of the calendar. The website blocks automated requests (403), only the PDF file can be downloaded.

### District of Andelfingen (KEWY, Stammheim, Trüllikon, Ossingen, Volken)

Waste and bulky goods of most municipalities of the district are collected by the Kehrichtorganisation Wyland (KEWY): one weekday per municipality or village from the [tour plan](https://kewy.ch/wp-content/uploads/Tourenplan-Kehrichtabfuhr.pdf), shifted dates on holidays from the yearly list ([2027](https://kewy.ch/wp-content/uploads/Verschiebung-2027.pdf)). They are maintained as rules in the config files.
Andelfingen (areas `Andelfingen`, `Humlikon`, `Adlikon`), Kleinandelfingen (areas `Kleinandelfingen`, `Alten`, `Oerlingen`), Benken ZH, Berg am Irchel, Dorf ZH, Flaach, Laufen-Uhwiesen, Marthalen, Rheinau, Thalheim an der Thur and Truttikon only contain waste and bulky goods for now, because their waste leaflets 2027 are not yet published (no stations).
Further collections come from the municipalities:
Stammheim (rule texts of the [collection page](https://www.stammheim.ch/abfalldaten), i-web, dates of 2027 as fixed dates; stations from /abfallorte),
Trüllikon ([Abfallmerkblatt 2027](https://www.truellikon.ch/_doc/7412809), linked on [/abfallkalender](https://www.truellikon.ch/abfallkalender)),
Ossingen ([waste page](https://www.ossingen.ch/verwaltung/abfall) with the areas `Dorf und Höfe` (Monday), `Dachsenhausen` (Wednesday) and `Gisenhard` (Thursday), paper, chipping service and hazardous waste from the [agenda](https://www.ossingen.ch/gemeinde/agenda)) and
Volken (rule texts of the [collection page](https://www.volken.ch/abfalldaten), station from /abfallorte).

### Bubikon, Dürnten, Grüningen and Rüti ZH

These municipalities of the district of Hinwil are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality (graphical PDFs, transferred manually):
Bubikon ([Abfallkalender 2027](https://www.bubikon.ch/_doc/7426126), waste in `Kreis 1` (Tuesday) and `Kreis 2` (Wednesday), the districts are only published as a map),
Grüningen ([Abfallkalender 2027](https://www.grueningen.ch/public/upload/assets/8984/Abfallkalender%202027.pdf)) and
Rüti ZH ([Abfallkalender 2027](https://www.rueti.ch/public/upload/assets/15372/Abfallkalender_Ruti_2027_web.pdf), areas `1` and `2` for Kreis I and II).
The stations are taken from the calendars. The websites of Grüningen and Rüti block automated requests (403), only the PDF files can be downloaded.
Dürnten has no calendar 2027 yet: the script `duernten.py` reads the [collection table](https://www.duernten.ch/abfallsammlungen) (i-web, only dates from today on, older dates are kept from the cache), waste and bulky goods (every Tuesday) come from a rule in [`duernten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/duernten.yml); organic waste and stations are missing.

### Egg, Fällanden, Maur and Mönchaltorf

These municipalities of the district of Uster are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality:
Egg ([Abfallkalender](https://www.egg.ch/_docn/6437477/Abfallkalender_2026.pdf), scanned PDF, the file under the URL of 2026 contains the calendar 2027; stations from the PDF),
Fällanden ([Abfallkalender 2027](https://www.faellanden.ch/_doc/7414663), paper is collected by local clubs for the whole municipality; stations from [/abfallorte](https://www.faellanden.ch/abfallorte)) and
Maur ([Entsorgungskalender 2027](https://www.maur.ch/public/upload/assets/9632/Entsorgungskalender%202027.pdf), the website blocks automated requests with 403).
Mönchaltorf has no calendar PDF: the script `moenchaltorf.py` reads the [collection table](https://www.moenchaltorf.ch/abfalldaten) (i-web, only dates from today on, older dates are kept from the cache), waste and bulky goods (every Monday), organic waste (every Tuesday from February to November) and cardboard come from rules in [`moenchaltorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/moenchaltorf.yml). The stations are taken from [/abfallorte](https://www.moenchaltorf.ch/abfallorte).

### Freienstein-Teufen and Hüntwangen

These municipalities of the district of Bülach are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality (transferred manually):
Freienstein-Teufen ([Abfallkalender](https://www.freienstein-teufen.ch/public/upload/assets/1438/Abfallkalender%20.pdf?fp=10), text PDF, the URL contains no year and is overwritten every year; the website blocks automated requests with 403, only the PDF file can be downloaded; the collection point at the Werkhof Rorbas is reserved for Rorbas and not included) and
Hüntwangen ([Abfallkalender 2027](https://www.huentwangen.ch/wp-content/uploads/2026/12/Abfallkalender-2027.pdf) with the [Zusatzblatt](https://www.huentwangen.ch/wp-content/uploads/2026/12/Zusatzblatt-zum-Abfallkalender-2027.pdf); the mobile hazardous waste collection also stops in the neighbouring municipalities, the place is in the description).
The stations are taken from the calendars.

### Fehraltorf and Lindau

These municipalities of the district of Pfäffikon are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality (graphical PDFs, transferred manually):
Fehraltorf ([Entsorgungsplan 2027](https://www.fehraltorf.ch/_doc/7393015), the `_doc` id changes every year; waste and bulky goods on Tuesday, organic waste on Wednesday, paper and cardboard collected by local clubs; stations Werkhof and Sennhüttenweg from the PDF) and
Lindau ([Abfallkalender 2027](https://www.lindau.ch/_doc/7432990), dates only as coloured days in the calendar; metal and the chipping service per village as areas `Grafstal`, `Kemptthal`, `Lindau`, `Tagelswangen` and `Winterberg`; stations from [/abfallorte](https://www.lindau.ch/abfallorte) and the main collection point Lindau Recycling).

### District of Dietikon: Aesch, Geroldswil, Oetwil an der Limmat and Weiningen

These municipalities of the district of Dietikon are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality (PDFs, transferred manually):
Aesch ZH ([Abfallkalender 2027](https://www.aesch-zh.ch/_doc/7396285), graphical PDF, the `_doc` id changes every year; waste and bulky goods on Thursday, garden waste on Monday; station Separatsammelstelle Werkgebäude from the PDF),
Geroldswil ([Entsorgungskalender 2027](https://www.geroldswil.ch/public/upload/assets/4114/Entsorgungskalender_2027.pdf?fp=1), the website blocks automated requests with 403, only the PDF file can be downloaded; additional paper and cardboard collections for the Geroldswil part of Fahrweid as area `Fahrweid`; station Wertstoffsammelstelle Giessacker),
Oetwil an der Limmat ([Entsorgungskalender 2027](https://www.oetwiladl.ch/public/upload/assets/11344/LOW_177258_Oetwil_Entsorgungskalender_2027_297x420_COv3.pdf), graphical PDF, new domain oetwiladl.ch; waste and bulky goods on Monday, organic waste on Friday; stations from the PDF) and
Weiningen ZH ([Entsorgungskalender 2027 Dorf und Fahrweid](https://www.weiningen.ch/_doc/7435792); paper and cardboard per area `Dorf` and `Fahrweid`; stations from [/abfallorte](https://www.weiningen.ch/abfallorte)).

### District of Winterthur: Altikon, Dägerlen, Dinhard, Ellikon an der Thur, Hagenbuch, Neftenbach, Pfungen, Schlatt ZH and Turbenthal

These municipalities of the district of Winterthur are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 of the municipality (PDFs, transferred manually). The GOViS websites block automated requests without a browser user agent (403):
Altikon ([2027 Abfallkalender](https://www.altikon.ch/public/upload/assets/2090/2027%20Abfallkalender.pdf), GOViS),
Dägerlen ([Abfall- und Entsorgungsplan 2027](https://www.daegerlen.ch/_doc/7435261), graphical PDF via `/abfall`, the `_doc` id changes every year),
Dinhard ([Übersicht der Sammel- und Häckseltouren 2027](https://www.dinhard.ch/public/upload/assets/8364/%C3%9Cbersicht%20der%20Sammel-%20H%C3%A4ckseltouren%202027.pdf) and the Abfall-Leitfaden, GOViS),
Ellikon an der Thur ([Abfallkalender 2027](https://www.ellikonanderthur.ch/public/upload/assets/3838/Abfallkalender%202027.pdf), GOViS),
Hagenbuch ([Abfallkalender 2027](https://www.hagenbuch-zh.ch/verwaltung/dienstleistungen.html/218/service/369), GOViS),
Pfungen ([Entsorgungsplan 2027](https://www.pfungen.ch/_docn/7430692/Entsorgungsplan_2027_der_Gemeinde_Pfungen.pdf) and the i-web rule texts `/abfallsammlung`),
Schlatt ZH ([Abfallkalender 2027](https://www.schlatt-zh.ch/wp-content/uploads/2026/12/Abfallkalender_2027.pdf), WordPress) and
Turbenthal ([Entsorgungskalender 2027](https://www.turbenthal.ch/public/upload/assets/4438/Entsorgungskalender%202027.pdf), graphical PDF, collection districts as areas `1`–`3`).
Neftenbach: garden waste and special waste from the i-web table [/abfalldaten](https://www.neftenbach.ch/abfalldaten) (script `neftenbach.py`), waste and bulky goods every Friday as rule, paper and cardboard from the pages of the waste types ([Papier](https://www.neftenbach.ch/_rte/abfallart/10294), [Karton](https://www.neftenbach.ch/_rte/abfallart/10307)); the chipping service is missing until the Recyclingkalender 2027 is published.
Stations from the calendars or `/abfallorte`.

### Bassersdorf

Bassersdorf doesnt expose any machine readable format. The CSV is generated from the config file [bassersdorf.yml](https://github.com/metaodi/openerz/blob/main/config/regions/bassersdorf.yml).

The information is taken from the [municipality website](https://www.bassersdorf.ch/politik-verwaltung/verwaltung/dienstleistungen-az.html/81/service/367)

### Embrach

Embrach doesn't expose any machine readable format, the CSV in genereted from the config file [`embrach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/embrach.yml).

The information is taken from the [municipality website](https://www.embrach.ch/dienstleistungen/7338)

### Wetzikon

Wetzikon provides a [calender via Antrahzit](https://www.wetzikon.ch/de/verwaltung/abteilungen/70_entsorgung-+-entw%C3%A4sserung), one for each "Kreis" and waste type.

### Galgenen

Galgenen (canton of Schwyz, collection by the Zweckverband Abfallentsorgung March) doesn't expose any machine readable format.
The CSV is generated from the config file [`galgenen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/galgenen.yml).

The rules are taken from the [table «Regelmässige Abfuhr» on the municipality website](https://www.galgenen.ch/abfalldaten)
and the yearly Entsorgungsmerkblatt (e.g. [2026 on the ZAM website](https://z-a-m.ch/galgenen/), [2027](https://www.galgenen.ch/_docn/7386703/Entsorgungsmerkblatt_2027.pdf)):
waste and bulky goods on Monday and Thursday (areas `galgenen`, `hinterberg` and `vorderberg`), organic waste, paper and cardboard with the dates of the Merkblatt.
The Zweckverband Abfallentsorgung March (ZAM) only shows the next collections as HTML (no ICS or API), but links the Merkblatt of each municipality.
The stations are [published](https://www.galgenen.ch/abfallorte) as well.

### Wiesendangen

Wiesendangen doesnt expose any machine readable format. The CSV is generated from the config file [wiesendangen.yml](https://github.com/metaodi/openerz/blob/main/config/regions/wiesendangen.yml).

The information is taken from the [municipality website](https://www.wiesendangen.ch/dienstleistungen/28321)

### Winterthur

Winterthur provides a [calender via Antrahzit](https://stadt.winterthur.ch/themen/leben-in-winterthur/abfall/abfallsammelstellen), one for each "Tour" and waste type.

### Hombrechtikon

Hombrechtikon doesn't expose any machine readable format, the CSV is generated from the config file [`hombrechtikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hombrechtikon.yml).

The information is taken from the [municipality website](https://www.hombrechtikon.ch/verwaltung/dienstleistungen.html/46/l/de/service/451)

### Gossau ZH

Gossau ZH doesn't expose any machine readable format, the CSV is generated from the config file [`gossau-zh.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gossau-zh.yml).

The information is taken from the [municipality website](https://www.gossau-zh.ch/ueber-uns/verwaltung/bauabteilung/entsorgung/)

### Seon

Seon doesn't expose any machine readable format, the CSV is generated from the config file [`seon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/seon.yml).

The information is taken from the [municipality website](https://www.seon.ch/verwaltung/dienstleistungen.html/21/egov_service/370)

### Stäfa

Stäfa publishes an [ICS file per year on the municipality website](https://www.staefa.ch/verwaltung/gemeindeverwaltung/dienstleistungen-a-z.html/339/egov_service/754).
The script [`staefa.py`](https://github.com/metaodi/openerz/blob/main/csv/staefa/staefa.py) reads the links to the ICS files from this page (dates until 31.12.2026).
The calendar 2027 is only available as [PDF](https://www.staefa.ch/public/upload/assets/4917/Abfallkalender%202027%20.pdf?fp=3), its dates are rules in the config file [`staefa.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/staefa.yml).

### Wollerau

Wollerau (canton of Schwyz, district of Höfe) publishes the collections as public Google calendars, one per waste type
(waste and bulky goods, organic waste, cardboard, paper, chipping service), linked on the page [«Recycling und Entsorgung»](https://www.wollerau.ch/leben-in-wollerau/77323).
The script [`wollerau.py`](https://github.com/metaodi/openerz/blob/main/csv/wollerau/wollerau.py) reads the calendar IDs from the links («In Google Kalender abonnieren», base64 encoded in the parameter `cid`)
and downloads the ICS files (`https://calendar.google.com/calendar/ical/<id>/public/basic.ics`, with recurring events).
The Google calendars start on 31.12.2026, the dates of 2026 are rules in the config file [`wollerau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wollerau.yml),
based on the [Entsorgungs- und Recyclingkalender 2026](https://www.wollerau.ch/_docn/6414941/Entsorgungs-_und_Recyclingkalender_2026.pdf).
The stations (Werkhof Fürti and the Aussensammelstellen) are listed on the same page and in the PDF calendar.

### Freienbach

Freienbach (canton of Schwyz, district of Höfe, with the villages Pfäffikon, Freienbach, Wilen, Bäch and Hurden) lists the collections of organic waste, cardboard, paper,
chipping service and the replacement dates of the waste collection in a [table on the municipality website](https://www.freienbach.ch/sammelstellenentsorgunglist) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Paper is collected in two areas (`wilen-baech-freienbach` and `pfaeffikon-hurden`), all other collections are the same in the whole municipality.
Waste and bulky goods are collected every Tuesday (rule in the config file [`freienbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/freienbach.yml));
if Tuesday is a public holiday, the municipality publishes a replacement date («Nachholtag») in the table, the holiday must be excluded in the config.
The stations are [published](https://www.freienbach.ch/freienbach/aktuelles/sammelstellenentsorgung/sammelstellen) as well (one detail page per collection point).

### Uetikon am See

Uetikon am See lists the collections of paper, cardboard, metal and special waste in a [table on the municipality website](https://www.uetikonamsee.ch/abfalldaten) (i-web, JSON in the attribute `data-entities`, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
The weekly collections (waste, bulky goods, organic) are generated from rules in the config file [`uetikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/uetikon.yml), based on the [Entsorgungskalender](https://www.uetikonamsee.ch/entsorgungskalender).

### Oberwil (BL)

Oberwil lists the collections of paper and cardboard (separately for the sides `ziegelei` and `bruderholz`), metal, bulky goods, chipping service, wood, Christmas trees, special waste and the replacement dates of the waste collection in a [table on the municipality website](https://www.oberwil.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste (Monday for `ziegelei`, Friday for `bruderholz`) and organic waste (Thursday) are generated from rules in the config file [`oberwil-bl.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberwil-bl.yml), based on the [list of waste types](https://www.oberwil.ch/abfallarten).
The stations are taken from the [list of collection points](https://www.oberwil.ch/abfallorte) (one detail page per collection point).

### Muttenz

Muttenz lists the collections of paper and cardboard (areas `sued` and `nord`), organic waste, chipping service, metal, plastic and Christmas trees in a [table on the municipality website](https://www.muttenz.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`), older entries are kept from the cache.
Waste and bulky goods (Tuesday for `sued`, Wednesday for `nord`) are generated from rules in the config file [`muttenz.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/muttenz.yml), based on the [Abfallkalender 2026](https://www.muttenz.ch/_doc/6535742). The stations are taken from the website and the calendar.

### Pfeffingen

Pfeffingen lists the collections of paper and cardboard, organic waste, chipping service, bulky goods and metal in a [table on the municipality website](https://www.pfeffingen.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`), older entries are kept from the cache.
Waste (every Tuesday) and special waste are generated from rules in the config file [`pfeffingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/pfeffingen.yml), based on the [Entsorgungskalender 2027](https://www.pfeffingen.ch/_doc/7374979).

### Aesch (BL)

Aesch lists the collections of organic waste, paper and cardboard, chipping service, bulky goods and metal in a [table on the municipality website](https://www.aesch.bl.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`), older entries are kept from the cache.
Waste (areas `west`, `ost` and `hauptstrasse`) and one collection of bulky goods missing in the table are generated from rules in the config file [`aesch-bl.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/aesch-bl.yml), based on the [Entsorgungsmerkblatt 2027](https://www.aesch.bl.ch/_doc/7415719).

### Erlenbach

Erlenbach publishes an [Abfallkalender](https://www.erlenbach.ch/de/dienstleistungen/entsorgung/) as PDF only (WordPress). The collections are generated from rules in the config file [`erlenbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/erlenbach.yml) (waste and bulky goods on Monday, organic on Wednesday, paper, cardboard, chipping service and special waste as dates). The stations are taken from the same calendar.

### Herrliberg

Herrliberg publishes an [Abfuhrplan](https://www.herrliberg.ch/verwaltung/dienstleistungen-a-z.html/217/service/397) as PDF (GOViS, coloured calendar). The collections are generated from rules in the config file [`herrliberg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/herrliberg.yml). The stations (Langacker, Humrigen, Parkplatz Post and Rotholz in Meilen) are taken from the same PDF.

### Männedorf

Männedorf lists paper, cardboard, metal, special waste, leaves and Christmas trees in a [table on the municipality website](https://www.maennedorf.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`, only collections from today on, older entries are kept from the cache). Waste and bulky goods (Thursday) and organic (Wednesday) are generated from rules in the config file [`maennedorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/maennedorf.yml), based on the Entsorgungskalender 2027 (PDF). The stations come from [/abfallorte](https://www.maennedorf.ch/abfallorte).

### Wallisellen

Wallisellen lists all collections in a [table on the municipality website](https://www.wallisellen.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`), split into the areas `Blau` and `Gelb`.
The table only contains collections from today on, older entries are kept from the cache.
Bulky goods are collected together with the waste.

### Olten, Hägendorf and Starrkirch-Wil

Olten, Hägendorf and Starrkirch-Wil (canton of Solothurn, district of Olten) list their collections in a table on the municipality website (`/abfalldaten`, i-web, parsed with `openerzpy.parse_iweb`, only collections from today on, older entries are kept from the cache). Olten has the areas `Linke Aareseite` and `Rechte Aareseite`; its plastics collection (`Kunststoffe`) is mapped to the waste type `plastic`. In Starrkirch-Wil, waste and bulky goods are a weekly rule (Fridays); the plastics collection is ignored.

### Gunzgen, Schönenwerd, Däniken, Kappel (SO), Dulliken, Fulenbach and Rickenbach (SO)

These municipalities of the district of Olten (canton of Solothurn) are maintained as rules (or fixed dates) in the config file, based on the waste calendar of the municipality: Gunzgen (ICS file on `/abfalldaten`), Schönenwerd, Däniken and Kappel (PDF calendar 2027), Dulliken (table on `/abfalldaten` and the rhythm on `/abfall`), Fulenbach (only waste, every Tuesday) and Rickenbach (single dates on the municipality website). The file links change with every upload, check the page for the current link.

### Lostorf and Zuchwil

Lostorf (canton of Solothurn, district of Gösgen) publishes an ICS file per year on its [waste calendar page](https://www.lostorf.ch/abfallkalender) (i-web, "Abfallkalender_Lostorf_<year> digital").
The script [`lostorf.py`](https://github.com/metaodi/openerz/blob/main/csv/lostorf/lostorf.py) reads the links of these files from the page. Paper and cardboard are collected on the same day.

Zuchwil (canton of Solothurn, district of Wasseramt) lists the collections of organic waste, paper, cardboard, the chipping service and special waste on its [waste calendar page](https://www.zuchwil.ch/de/abfallwirtschaft/abfallkalender/) (Weblication CMS, only collections from today on, older entries are kept from the cache, [`zuchwil.py`](https://github.com/metaodi/openerz/blob/main/csv/zuchwil/zuchwil.py)).
Waste and bulky goods are rules in [`zuchwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zuchwil.yml) with the areas `Birchi` (Tuesday and Friday) and `Übriges Gemeindegebiet` (Monday and Thursday), based on the [waste page](https://www.zuchwil.ch/de/abfallwirtschaft/) and the Entsorgungsblatt (PDF). On holidays there is no collection and no replacement date.

### Solothurn

The city of Solothurn publishes the [Entsorgungsblatt](https://www.stadt-solothurn.ch/_doc/7424689) as scanned PDF; the dates are transferred manually into [`solothurn.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/solothurn.yml).
Waste and bulky goods, cardboard and paper have their own areas (like the Ökibus tours in Dübendorf): `Kehr MO`, `Kehr DI`, `Kehr FR` (waste), `Kar 1` to `Kar 4` and `Kar E` (cardboard), `Pap 1` to `Pap 4` (paper).
The areas are only published as maps (no list of streets), one area per waste type has to be chosen. Since these areas have no common waste type, they share one column in the PDF calendar.
Organic waste (every Wednesday), the chipping service and the metal collection are valid for the whole city.

### Bettlach, Gerlafingen and Breitenbach

These municipalities of the canton of Solothurn are maintained as rules (or fixed dates) in the config file, based on the waste calendar 2027 (PDF) of the municipality:
Bettlach ([Entsorgungsplan](https://bettlach.ch/site.html?sid=88&OID=14), organic waste with the areas `Nord` and `Süd`),
Gerlafingen ([Entsorgungskalender](https://www.gerlafingen.ch/entsorgenfs)) and
Breitenbach ([Abfallkalender](https://www.breitenbach.ch/abfallkalender), without the metal collection whose dates don't match the weekdays in the calendar 2027).

### Buchegg, Dornach, Hofstetten-Flüh and Luterbach

These municipalities of the canton of Solothurn list their collections in a table on the municipality website (i-web, parsed with `openerzpy.parse_iweb`, only collections from today on, older entries are kept from the cache):

- Buchegg: [table](https://www.buchegg-so.ch/abfalldaten) with waste and organic waste, the areas are the 12 villages. Paper and the chipping service are missing, no dates for 2027 are published.
- Dornach: [table](https://www.dornach.ch/abfallsammlung) with organic waste (areas `Ost` and `West`), paper and cardboard. Waste and bulky goods are a weekly rule in [`dornach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dornach.yml); no replacement for Good Friday 2027 (`Ost`) is published yet.
- Hofstetten-Flüh: [table](https://www.hofstettenflueh.ch/abfalldaten), waste as weekly rule with replacement dates in [`hofstetten-flueh.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hofstetten-flueh.yml). There is no collection of organic waste.
- Luterbach: [table](https://www.luterbach.ch/abfalldaten), waste as weekly rule in [`luterbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/luterbach.yml)

### Further municipalities in Solothurn

These rule configs are transferred manually from the yearly PDF calendars, the collection stations come from the calendars or the municipality websites:

- Egerkingen: [Abfallkalender 2027](https://www.egerkingen.ch/_rtr/publikation_358963), [`egerkingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/egerkingen.yml)
- Langendorf: [Recycling- und Entsorgungsplan 2027](https://langendorf-so.ch/assets/Onlineschalter/262678_EWG_Langendorf_Entsorgungskalender_2027-web.pdf), [`langendorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/langendorf.yml)
- Lommiswil: [Abfallkalender 2027](https://www.lommiswil.ch/abfallkalender.html), [`lommiswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/lommiswil.yml)
- Neuendorf: [Entsorgungskalender 2027](https://www.neuendorf.ch/dokumente/02_dienstleistungen/agenda/Entsorgungskalender2027.pdf), [`neuendorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/neuendorf.yml)
- Niedergösgen: [Entsorgungsplan 2027](https://www.niedergoesgen.ch/_rtr/publikation_656866), [`niedergoesgen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niedergoesgen.yml)
- Obergösgen: [Abfallkalender 2027](https://www.obergoesgen.ch/abfallkalender), [`obergoesgen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/obergoesgen.yml)
- Oensingen: [Abfallmerkblatt 2027](https://www.oensingen.ch/abfallmerkblatt), [`oensingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oensingen.yml)
- Recherswil: [Entsorgungskalender 2027](https://www.recherswil.ch/abfall), [`recherswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/recherswil.yml)
- Subingen: [Dorfkalender 2027](https://www.subingen.ch/images/content/2027_Dorfkalender_2.pdf) and [waste page](https://www.subingen.ch/de/Verwaltung/Abfall), [`subingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/subingen.yml)
- Trimbach: [Abfallkalender 2027](https://www.trimbach.ch/abfallkalender), [`trimbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/trimbach.yml) (waste zones `rot` and `blau`). Two paper dates of the PDF (11.03. and 08.07.) differ from the website, the dates of the website (10.03. and 07.07.) are used.
- Wangen bei Olten: [Abfallkalender 2027](https://www.wangenbo.ch/images/Abfallkalender_2027.pdf), [`wangen-bei-olten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wangen-bei-olten.yml). The calendar has no dates for bulky goods ("about every 7 days"), they are entered together with the waste.
- Wolfwil: [Abfall- und Recyclingkalender 2027](https://www.wolfwil.ch/abfallurecyclingkalender), [`wolfwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wolfwil.yml)

### Sursee

Sursee (canton of Lucerne, member of GALL) lists all collections in a [table on the municipality website](https://www.sursee.ch/abfallsammlung) (i-web, parsed with `openerzpy.parse_iweb`; the page is `/abfallsammlung`, not `/abfalldaten`).
The table only contains collections from today on, older entries are kept from the cache.
From 2027, the waste collection alternates between "Kehrichtabfuhr" and "Kehrichtabfuhr + Aussentour": the area `stadt` is served every Thursday, the area `aussentour` every other Thursday.
The streets of the Aussentour are not published, the areas have to be checked once the Entsorgungskalender 2027 is published.
In December 2026 the waste collection is missing in the table, it is generated from a rule in [`sursee.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/sursee.yml) based on the [Entsorgungskalender 2026](https://www.sursee.ch/publikationen/594803) (every Thursday).
Bulky goods are collected together with the waste, paper and cardboard together.

### Oberkirch

Oberkirch (canton of Lucerne, district of Sursee) lists most collections in a [table on the municipality website](https://www.oberkirch.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`): organic waste, Christmas trees, paper and cardboard, chipping service and the waste collection of the area `Berggebiet` (Aussentouren).
The table only contains collections from today on, older entries are kept from the cache.
The weekly waste collection of the areas `Dorf und Münigen` (Friday) and `Haselwart, Haselmatte, Breiten, Campus Sursee` (Thursday) is missing in the table, it is generated from rules in [`oberkirch.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberkirch.yml) based on the [Abfallentsorgungskalender 2027](https://www.oberkirch.ch/_rtr/onlinedienst_86113) (PDF), as well as the Aussentour of 16.04.2027 which is missing in the table.
Organic waste, Christmas trees, paper and cardboard are not collected in the `Berggebiet`.
The collections of hazardous waste (in Luzern, Sempach and Sursee) and the Repair Café are ignored.

### Municipalities in the canton of Lucerne

Most of these municipalities belong to the waste association [GALL](https://www.gall-lu.ch/). GALL publishes weekday and tours per municipality, but no dates, and the even/odd weeks of the Aussentouren are not always updated for the new year (2026 has 53 weeks).
The dates are therefore taken from the calendar of each municipality only. In most cases the households of an Aussentour are not published.

Table on the website (i-web, parsed with `openerzpy.parse_iweb`, older entries are kept from the cache):

- Ballwil: [table](https://www.ballwil.ch/abfalldaten), waste as rules from the [Entsorgungskalender 2027](https://www.ballwil.ch/publikationen/301432)
- Ermensee: [table](https://www.ermensee.ch/abfallsammlungen), waste (`Siedlungsgebiet`) and Christmas trees as rules. **The replacement dates for waste on holidays and the Aussentour are missing**, they are not published for 2027 yet.
- Ruswil: [table](https://www.ruswil.ch/abfalldaten) with all collections. `Werthenstein` is the part belonging to Ruswil, not the municipality of Werthenstein.

Rules in the config files, transferred manually from the yearly calendar:

- Alberswil: [Terminkalender 2027](https://www.alberswil.ch/wirtschaft/entsorgung/) (dates marked by colour only). The 30.06.2027 is not marked and therefore missing, probably an error in the calendar.
- Büron: [lists of dates](https://www.bueron.ch/index.php?apid=4750889) (anthrazit)
- Dagmersellen (with Uffikon and Buchs): [Entsorgungsplan and Jahreskalender 2027](https://dagmersellen.ch/wirtschaft/entsorgung/)
- Egolzwil: [Entsorgungskalender 2027](https://www.egolzwil.ch/_doc/7421701)
- Escholzmatt-Marbach (not in GALL): [Merkblatt Kehrichtabfuhr 2027](https://www.escholzmatt-marbach.ch/wp-content/uploads/2026/12/Merkblatt-Kehrichtabfuhr-2027.pdf). The dates for organic waste in January, February and December are not published.
- Ettiswil: [Entsorgungskalender 2027](https://ettiswil.ch/entsorgungskalender-2027/)
- Fischbach (`fischbach-lu`): [Abfallentsorgungskalender 2027](https://www.fischbach-lu.ch/images/content/Abfallentsorgungkalender-2027.pdf)
- Geuensee: [Entsorgungsplan 2027](https://www.geuensee.ch/mm/Entsorgungsplan_2027.pdf)
- Grossdietwil: [Abfallkalender 2027](https://www.grossdietwil.ch/verwaltung/entsorgung/), with the [corrected replacement dates](https://www.grossdietwil.ch/abfallkalender-falsche-verschiebedaten/)
- Hergiswil bei Willisau (`hergiswil-lu`, `hergiswil` is the municipality in Nidwalden): [Entsorgungsplan 2027](https://hergiswil-lu.ch/wp-content/uploads/2026-2027-Entsorgungsplan.pdf)
- Hildisrieden: [Entsorgungsdaten 2027](https://www.hildisrieden.ch/_doc/7441741)
- Rain: [Abfalldaten 2027](https://www.rain.ch/_doc/7293412)
- Schlierbach: [Jahreskalender 2027](https://www.schlierbach.ch/verwaltung/entsorgung)
- Triengen (with Kulmerau, Wilihof and Winikon): [Entsorgungskalender and Jahreskalender 2027](https://www.triengen.ch/verwabfall), the paper date of Wilihof is corrected on the website (26.02. instead of 26.03.)
- Willisau (with Gettnau): [Abfallentsorgung 2027](https://willisau.ch/leben-wohnen/leben/entsorgung/)

The collection stations come from the calendars and websites of the municipalities.

### Hochfelden

Hochfelden publishes [ICS files per year](https://hochfelden.ch/verwaltung/dienstleistungen/dienstleistungen-details/abfallkalender) (one for all collections and one per waste type).
The script [`hochfelden.py`](https://github.com/metaodi/openerz/blob/main/csv/hochfelden/hochfelden.py) reads the links to the `*Gesamt.ics` files from this page.

### Glarus

Glarus publishes the recycling calendar and leaflets (PDF) on the [municipality website](https://www.glarus.ch/verwaltung/bau-und-versorgung/unterhaltsdienst/entsorgung-copy-1.html/6405). Only the calendar 2026 is published (as of December 2026).
The data is transferred manually into rules in the config file [`glarus.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/glarus.yml); the areas are the districts (Glarus, Netstal, Ennenda, Riedern). The stations are the four municipal collection points.

### Glarus Nord

Glarus Nord publishes the [recycling calendar 2026](https://www.glarus-nord.ch/public/upload/assets/63549/GLN_Recycling-Kalender_2026_ES.pdf) (PDF with the collection plan per district) and a leaflet for the green waste collection. Stations: [municipality website](https://www.glarus-nord.ch/online-schalter/bau-und-umwelt/sammelstellen.html/7185).
The data is transferred manually into rules in [`glarus-nord.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/glarus-nord.yml) (2026 only).

### Glarus Süd

Glarus Süd publishes one collection plan per year (PDF) and area (Braunwald, Grosstal, Sernftal, Schwanden) on the [municipality website](https://www.glarus-sued.ch/onlineschalter/tiefbau-und-werke.html/3606).
The data is transferred manually into rules in [`glarus-sued.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/glarus-sued.yml) (2026 and 2027, areas are the villages); the stations are read from the symbols of the plans.

### Glattfelden

Glattfelden publishes the collection dates on the [municipality website](https://www.glattfelden.ch/politik-verwaltung/verwaltung/dienstleistungen-a-z.html/462/service/683) (text and PDF leaflets).
The data is transferred manually into rules in the config file [`glattfelden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/glattfelden.yml).

### Wil ZH

Wil ZH publishes a yearly [Entsorgungskalender as PDF](https://www.wil-zh.ch/_docn/7307710/Entsorgungskalender_2027.pdf).
The data is transferred manually into rules in the config file [`wil-zh.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wil-zh.yml).

### Winkel

Winkel publishes a yearly Abfallkalender as PDF ([2026](https://www.winkel.ch/_doc/7435942), [2027](https://www.winkel.ch/_doc/7435570)) on the [municipality website](https://www.winkel.ch/abfall).
The dates of cardboard, paper, chipping service and special waste are also listed in the [collection table](https://www.winkel.ch/abfalldaten) (i-web, only future dates).
The data is transferred manually into rules in the config file [`winkel.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/winkel.yml).
The collection stations are taken from the [list of collection points](https://www.winkel.ch/abfallorte) on the municipality website.

### Fribourg

The city of Fribourg collects on fixed weekdays in the whole city (household waste Monday and Thursday, paper and cardboard Wednesday, organic waste Tuesday; in the zone centre-ville only the time differs), see the page [Gestion des déchets](https://www.ville-fribourg.ch/dechets).
According to the [Calendrier des déchets 2026](https://www.ville-fribourg.ch/sites/default/files/2026-01/calendrier_dechet_2026.pdf) (PDF) there is no collection on holidays and the dates are not replaced; the holidays of the region (with the Immaculate Conception on 8 December) are listed in [`fribourg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/fribourg.yml).
The dates of 2027 follow the same rules (calendar 2027 not yet published in December 2026).
The collection stations are the [15 points de récolte](https://www.ville-fribourg.ch/dechets/points-recolte) and the Déchetterie des Neigles.

### Köniz

The [online calendar of Köniz](https://www.koeniz.ch/wohnen/abfall--entsorgung/abfallkalender.page/1081) is the Köniz app on the anthrazit platform (`koeniz.citymobile.ch`), which offers one ICS file per Ortsteil and waste type (the `apid` are listed in `koeniz.py`).
The feeds only contain dates from today on, older dates are kept from the cache. The areas are the 11 Ortsteile; the dates were checked against the [Abfallmerkblatt 2027](https://www.koeniz.ch/public/upload/assets/25223/Abfallmerkblatt%202027.pdf) (4 Kreise).
Waste and bulky goods share their dates, as do paper and cardboard; the Christmas tree collection is listed as organic waste. The collection stations come from the list «Sammelstellen» of the app (oil only at the Entsorgungshof Werkhof).

### Dietikon

The dates of Dietikon come from the [Entsorgungskalender 2027](https://www.dietikon.ch/_doc/7391398) (PDF) and are generated from rules in [`dietikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dietikon.yml); the i-web table [`/abfalldaten`](https://www.dietikon.ch/abfalldaten) only contains a part of them and served as a cross-check.
The areas depend on the waste type: `Zone 1`–`Zone 3` for waste and bulky goods, `Ost` and `West` for the chipping service; all other collections are for the whole town.
The collection stations come from the i-web list `/abfallorte` and the PDF.

### Vernier

Vernier publishes the [Calendrier des déchets 2027](https://www.vernier.ch/vie-pratique/proprete-et-dechets/levee-des-dechets) (PDF with icons), transferred into rules in [`vernier.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/vernier.yml) with the replacement dates of the holidays.
There are two areas: `Immeubles` and `Zone villas` (no collection of waste and paper on Wednesday); the PDF has no list of the streets of the zone villas. Glass is included as `glass`; PET is also collected door to door but is not a waste type of OpenERZ.
The collection stations are the points de récupération communaux of the SITG layer `GOL_DECHETTERIE` (`vernier_stationen.py`, zip codes from swisstopo).

### Lancy

Lancy publishes the [Calendrier voirie 2027](https://www.lancy.ch/prestations/gestion-des-dechets) as a graphic PDF (one page per month, blue for Petit-Lancy, orange for Grand-Lancy) and as an accessible text version with the weekday rules and the éco-points.
The rules in [`lancy.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/lancy.yml) were checked against all month pages, including the replacement dates of the holidays. The door-to-door collection is being replaced by underground éco-points and only applies where it still exists.
The collection stations are the éco-points of the SITG layer `GOL_DECHETTERIE` (`lancy_stationen.py`, zip codes from swisstopo).

### Carouge

Carouge has new collection zones (rouge, jaune, verte) from 1 January 2027, see the [Calendrier de levée des déchets 2027](https://www.carouge.ch/sites/default/files/2026-11/2027-01-01-vdc-calendrier-collecte-dechets-1.pdf) (PDF) with the weekdays per zone and a table of the holidays (cancelled or moved), transferred into [`carouge.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/carouge.yml).
The zone of an address is shown on a map of the city. Glass, PET and the bulky goods (on appointment) are left out.
The collection stations come from the SITG layer `GOL_DECHETTERIE` (`carouge_stationen.py`, zip codes from swisstopo).

### Genève

The Ville de Genève collects on fixed weekdays per sector. The sectors come from the [GIS of the city](https://sitv.geneve.ch/arcgis/rest/services/vdg/VDG_APPL_DATA/MapServer) (layer 115 household waste and 114 organic waste: rive gauche and rive droite; layer 116 paper and cardboard: sectors A, B, C, D and X), the app «Déchets Genève» uses the same data.
The rule config [`geneve.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/geneve.yml) combines them into 7 areas (paper sector × rive gauche/droite).
The shifts on holidays are taken by hand from the PDF [«Reports des levées 2027»](https://www.geneve.ch/document/reports-levees-voirie-2027-ville-geneve) (organic waste and paper are dropped, household waste is moved; in weeks with a holiday on Monday the whole week moves).
The collection stations are the public écopoints of the city (layer 117, `geneve_stationen.py`, zip codes from swisstopo, no oil).

### Lausanne

The city of Lausanne publishes the [Calendrier des déchets 2027](https://www.lausanne.ch/calendrier-des-dechets) (PDF, with a street index of the zones) and an [online calendar per address](https://www.lausanne.ch/apps/ramassage/calendrier-ramassage.php).
The rule config [`lausanne.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/lausanne.yml) follows the weekdays of the 7 zones (1, 2, 3A, 3B, 4, 5, 6) and was checked against the yearly grid of every zone in the PDF: waste, paper and cardboard are dropped on holidays, organic waste is moved.
The glass collection is not included yet and the mobile déchèteries are left out. The collection stations are the 63 écopoints of the app (`lausanne_stationen.py`, zip codes from swisstopo); the fixed déchèteries are not included.

### MEMODéchets

Municipalities: La Chaux-de-Fonds, Villars-sur-Glâne, Marly, Düdingen, Mont-Vully, Le Locle, Val-de-Travers, Milvignes, Boudry, Le Landeron, Préverenges, Avenches, Moutier, and since the second group (2027) 61 further municipalities in the cantons of Fribourg, Neuchâtel, Jura, Vaud and in the Bernese Jura (region keys in `memodechets.py`, e.g. `murten`, `porrentruy`, `moudon`, `tramelan`, `granges-paccot`), plus 14 more in the Bernese Jura: `belprahon`, `corcelles-be`, `cormoret`, `court`, `loveresse`, `mont-tramelan`, `nods`, `orvin`, `perrefitte`, `pery-la-heutte`, `petit-val`, `rebevelier`, `sonceboz-sombeval`, `sorvilier`, and 11 more in the cantons of Fribourg, Jura and Neuchâtel: `avry`, `giffers`, `les-genevez-ju`, `matran`, `prez`, `rechthalten`, `rochefort`, `soubey`, `st-silvester`, `tentlingen`, `val-terbi`, and two more in the canton of Fribourg: `bulle`, `saint-aubin-fr`, and the towns `delemont` (JU) and `payerne` (VD), and in the canton of Jura `courrendlin`, `courroux` and `courtetelle`.

[MEMODéchets](https://www.memodechets.ch) (Fondation Arc Jurassien Déchets) is the waste app of about 250 municipalities in the cantons of Jura, Fribourg, Neuchâtel, the Bernese Jura and some municipalities of Vaud.
`csv/memodechets/memodechets.py` reads the zones of a municipality from its street list (`/Main/Streets`), the tour of every zone from its page (`/Main/Logo/<id>`) and the dates from the JSON of the tour (`/Main/Tournees/<id>`, holidays are ignored).
To add a municipality, an entry in the dict `municipalities` of the script and a config with `cache:` are enough (further waste types may need an entry in `waste_type_map`). Municipalities without a street list or with several entries (e.g. Le Locle and Les Brenets, Moutier Quartier 1/2, Düdingen with four tours) list their tours explicitly (`tours`: page, area, zip, ignored waste types, area per weekday).
The check of all MEMODéchets entries for 2027 is noted per municipality in `research/gemeinden.csv`; Bex, Lucens and Romanel-sur-Lausanne are not integrated because their data does not match the PDF of the municipality.
Delémont (two zones) is integrated although its dates are only published until March 2027. Payerne has one tour with three types of household waste, one per sector (map in the guide of the municipality: Secteur Ouest, Secteur Est, Hameaux et Trey).
In Courrendlin and Courtételle the household waste dates are those of the official calendar although the bags go into Moloks; Courroux only lists containers of 800 litres, which are left out. Organic waste in Courrendlin is only published until March 2027. The stations of Courrendlin and Courtételle are entered by hand from the guides.
In La Chaux-de-Fonds the household waste goes into underground containers, so only organic waste, paper and cardboard are collected door to door (zones A–K). The collection stations of all MEMODéchets regions come from the map of MEMODéchets (`csv/memodechets/memodechets_stationen.py`, only places within the municipality, zip codes from swisstopo). Points for organic waste only (mostly containers along the streets, e.g. in Plaffeien and Lajoux) are skipped.

Some tours carry an annotation (`annotation`) with the area they apply to (e.g. Ueberstorf «Hostettle»); Murten has duplicate tours in German and French (the German one is used); type 11 «Papier et carton» yields both paper and cardboard. Several entries also list opening hours of a déchèterie or a skip (e.g. Sorens, Vaulruz, Morlon, Marsens); they are not collections and are ignored with `skip_types`. Some municipalities collect household waste only in containers or Moloks, so MEMODéchets has no door-to-door household waste for them (e.g. Tramelan, Valbirse, Porrentruy, Eschert, Romont BE, Develier). Stations of municipalities whose déchèterie belongs to the association and lies in another municipality are taken without the BFS filter (e.g. Granges-Paccot, Givisiez, Morlon, Pierrafortscha, Vallon, Brot-Plamboz). The tour option `type_map` maps a type only for one tour: in Loveresse the weekly «Conteneur 800 litres» is the household waste. In Giffers, Tentlingen, Rechthalten and Rochefort the branch collections (types «Souche et tronc d'arbre» or «Déchets de jardin») are mapped to `chipping_service`. In Val Terbi only the first bulky goods collection of 2027 was published in December 2026. Bulle has two sectors (Nord, Sud) with identical dates in 2027, so it has no areas; its about 100 street containers for bags and paper are not collection stations. In Saint-Aubin FR the weekly tour is for private containers. For Perrefitte, Belprahon and Cormoret (Village) MEMODéchets lists no household waste. Not integrated (see `research/gemeinden.csv`): Laténa (tour incomplete), Saignelégier (mixed localities), Marsens, Billens-Hennens, La Côte-aux-Fées, Pleigne, Courchavon (no regular collection), Haute-Sorne (only organic waste until March 2027) and the municipalities whose waste types end early in the year.

### Rapperswil-Jona

Rapperswil-Jona lists all collections in the [table «Abfallsammlung»](https://www.rapperswil-jona.ch/abfallsammlung) on the municipality website (i-web, only dates from today on, older dates are kept from the cache).
For the dates of 2027 the table does not contain the Kehrichtkreis, so `rapperswil-jona.py` reads it once from the detail page of every date and keeps it in `cache/rapperswil-jona_kreise.csv` (the first download takes about 35 minutes, later runs only fetch new dates).
The streets of the Kreise 1–8 are shown on the map [Abfallkreise](https://www.rapperswil-jona.ch/abfallkreise) (PDF). The collection stations come from the i-web list `/abfallorte`.

### Illnau-Effretikon

`illnau-effretikon.py` reads cardboard, paper and the mobile special waste collection from the i-web table [«Abfalldaten»](https://www.ilef.ch/abfalldaten) (only dates from today on, older dates are kept from the cache). Household waste, bulky goods and garden waste are rules per collection district (`1`–`4`) from the [Abfallkalender 2027](https://www.ilef.ch/_doc/7406047) (PDF, the `_doc` id changes every year). The collection stations come from the i-web list `/abfallorte`.

### Liestal

Rules from the [Entsorgungskalender 2027](https://www.liestal.ch/_doc/7423360) (PDF, linked on [/verwaltungabfall](https://www.liestal.ch/verwaltungabfall)): household waste and bulky goods for `kreis 1` (Friday) and `kreis 2` (Tuesday), garden waste every Wednesday, paper, cardboard, chipping service and special waste as single dates. The streets of the Kreise are only on a plan (PDF). The collection stations come from the i-web list `/abfallorte`.

### Martigny

Rules from the [page «Moyens de collecte»](https://www.martigny.ch/fr/votre-quotidien/gestion-des-dechets/moyens-de-collecte-1464/) of the city: household waste in the `Zone bleue` (Monday and Thursday) and `Zone rose` (Tuesday and Friday), paper and cardboard every Wednesday, holiday replacements from the table on the page. The zones are only shown on a map (image); outlying areas with a single collection day are not modelled. The collection stations are the mobile écopoints and the déchetterie.

### Burgdorf

`burgdorf.py` reads the HTML list of the [Abfallkalender](https://www.burgdorf.ch/de/abfallwirtschaft/abfallkalender/) (Weblication, only dates from today on, older dates are kept from the cache) with the areas `Kreis A` and `Kreis B` (the streets are only on the route plan, an image). The collection stations come from the list of the Abfallsammelstellen of the city.

### Gossau SG

`gossau-sg.py` reads one ICS per waste type and area from the waste app of ZAB Bazenheid (anthrazit, [apid 3414158](https://zab.citymobile.ch/index.php?apid=3414158), only dates from today on, the server answers with 429 when queried too fast): areas Gossau, Degenau, Arnegg and Weiler und Höfe. Household waste goes into underground containers; the collection on Tuesday (Degenau Monday) is for business containers and bulky goods. The collection stations come from the i-web list `/abfallorte`.

### info-tri.ch (Montreux, Vevey, La Tour-de-Peilz)

[info-tri.ch](https://info-tri.ch) is the waste guide of the Riviera vaudoise. `csv/infotri/infotri.py` reads the calendar per month (and sector) from `/<municipality>/calendrier.php` (Montreux: sectors `Est` and `Ouest`, the sector of an address is only on the map of cartoriviera.ch; Vevey: one area). The year shown on the page is unreliable, so the date is taken from the request parameters. Paper and cardboard are collected together. The collection stations are written by `csv/infotri/infotri_stationen.py` (Montreux from the map of info-tri.ch, Vevey from the table in the Guide des déchets). La Tour-de-Peilz (one area) is also included; its collection stations come from the table «Localisation des écopoints» in the PDF of info-tri.ch (2026) plus the Déchèterie de La Faraz.

### Ostermundigen

Rules from the [Abfuhrplan 2027](https://www.ostermundigen.ch/wAssets/docs/leben-und-wohnen/wohnen/abfall-und-recycling/Gebuehrenanpassung-2027/2027_Abfuhrplan.pdf) (PDF, one area): household waste and bulky goods on Tuesday and Friday, garden waste on Monday, paper and cardboard on Thursday, metal on six dates, with the exceptions of the PDF. The collection stations come from the lists of the Abfallsammelstellen.

### ZKRI (Innerschwyz)

The [Sammelkalender](https://daten.zkri.ch/web/Sammelkalender/sammelkalender.html) of ZKRI (Zweckverband Kehrichtentsorgung Region Innerschwyz) has a JSON API without login. `csv/zkri/zkri.py` reads the collection areas, the streets and the dates per area and waste type (`kunden_WANN_auswahl_form.php`, `kunden_sammlung_ausw_cont.php`) for `arth`, `gersau`, `ingenbohl`, `kuessnacht`, `lauerz`, `morschach`, `muotathal`, `rothenthurm`, `sattel`, `schwyz`, `steinen`, `steinerberg`. Holiday replacements come from the API. Schwyz, Ingenbohl and Küssnacht have `area_type: street` with the mapping street -> collection area in `cache/<region>_areas.csv` (dates per area in `cache/<region>.csv`), Arth has the areas Arth and Goldau. A download needs about 140 requests, so `.github/refresh_intervals.yml` limits it to once a week. The collection stations of Schwyz come from the i-web list `/abfallorte` of the municipality.

### Aarau

Rules from the [Entsorgungskalender 2027](https://www.aarau.ch/_docn/7433032/WEB_WerkhofAarau_Entsorgungskalender27_A4_8S_DE.pdf) of the Werkhof Aarau (PDF with a monthly grid, read cell by cell): areas Nord, Süd and Rohr (Süd and Rohr share the dates). The collection stations come from the [list of the city](https://www.aarau.ch/_rte/thema2/98257).

### Baden

Rules from the [Entsorgungskalender 2027](https://www.baden.ch/_doc/7389700) (PDF): areas Ost, West and Turgi, household waste, bulky goods and garden waste by weekday, paper and cardboard on dates, with the table of postponements. The collection stations (glass, cans, textiles per quarter) come from the PDF.

### Lyss

Rules from the [Entsorgungs-Kalender 2027](https://www.lyss.ch/wAssets/docs/B-P/Entsorgungs-Kalender-2027.pdf) (PDF): areas Zone 1 to 4 and Busswil (the street list is only in the PDF), paper and cardboard on dates per area. The collection stations come from the PDF.

### Nyon

Rules from the [calendrier des déchets 2026-2027](https://www.nyon.ch/media/document/2/calendrierdechet-2026-27-print.pdf) (PDF): sectors Nord and Sud, cardboard on dates per sector. The collection stations (Déchèterie and 10 of the 22 écopoints) come from recycling-map.ch and are incomplete.

### Onex

Rules from the [levée des déchets 2027](https://www.onex.ch/media/document/0/levee-des-dechets-2027-3-volets-v3-web.pdf) (PDF with tables of exceptions): zones Nord, Centre and Sud, plus the dates of the déchetterie mobile (`mobile`). The écopoints come from the SITG layer `GOL_DECHETTERIE` (`csv/onex/onex_stationen.py`, run manually, not part of `generate_csvs.sh`).

### Steffisburg

Rules from the [Abfallkalender 2027](https://www.steffisburg.ch/de/verwaltung/dokumente/dokumente/tiefbau_umwelt/3_11_Abfallkalender_2027_8_Seiten_592x210mm-1.pdf) (PDF): areas Kreis 1 (with Schwendibach), Kreis 2 and Kreis 3 (the street lists are only in the PDF), paper, cardboard and metal on dates. The collection stations come from the PDF.

### Wil SG

Rules and dates from the three PDFs of the [Abfall-Agenda 2027](https://www.stadtwil.ch/topics/abfall/abfall-agenda) (Wil Nord, Wil Süd, Bronschhofen/Rossrüti): areas NO, NW, SO, SW, Bronschhofen and Rossrüti according to the street directory (PDF). The collection stations come from the [directory of the city](https://www.stadtwil.ch/directories/sammelstellen).

### Wohlen AG

Rules from the [Entsorgungsplan 2027](https://www.wohlen.ch/_doc/7395175) (PDF): household waste and bulky goods in Zone 1 (Tuesday) and Zone 2 (Friday), garden waste, paper and cardboard. The chipping service is on request only and not included. The collection stations come from the i-web list `/abfallorte`.

### Flawil and Uzwil (ZAB)

The ZAB app (anthrazit, `zab.citymobile.ch`) has one ICS per tour and waste type (`/appl/ical.php?apid=<id>`) with dates from today only. `csv/zab/zab.py` reads them for `flawil` and `uzwil` and keeps older dates from the cache (the VTIMEZONE blocks of the feeds contain bogus dates, only VEVENT is read). Household waste is collected from commercial containers only (households use underground containers), bulky goods on the same days. A download makes many requests and the server throttles (429), so `.github/refresh_intervals.yml` limits it to once a month. The collection stations come from the Abfall-Agenda PDFs.

### Münchenstein and Pratteln

Rules from the Abfallkalender 2027 PDFs of [Münchenstein](https://www.muenchenstein.ch/_doc/7368628) (Kreis Ost and West) and [Pratteln](https://www.pratteln.ch/_doc/7362601) (Nord and Süd), cross-checked with the i-web table `/abfalldaten`. The collection stations come from the PDFs and the i-web list `/abfallorte`.

### Municipalities in the canton of Basel-Landschaft

Unless noted otherwise, the collections are generated from rules in `config/regions/<region>.yml`, based on the calendar 2027 (PDF) of each municipality, and the stations are taken from the same PDF.

- Bennwil, Buckten, Diegten, Häfelfingen, Lauwil, Liedertswil, Niederdorf, Nusshof, Oberdorf (BL), Reigoldswil, Tenniken, Titterten, Waldenburg and Wittinsburg: Entsorgungskalender 2027 of the [Autogesellschaft Sissach-Eptingen AG (AGSE)](https://www.agse.ch), one PDF with the same layout per municipality, linked on `https://www.agse.ch/de/gemeinde/<name>.php` (a grid with a column per month)
- Hemmiken, Kilchberg (BL), Oltingen, Rickenbach (BL), Rothenfluh, Tecknau and Wenslingen: Abfallkalender 2027 of the members of the [Oberbaselbieter Abfallverband (OBAV)](https://www.obav.ch/index.php/verbands-gebiet/mitgliedsgemeinden), published on the municipality websites (the list of the OBAV is partly outdated)
- [Buus](https://www.buus.ch/verwaltung/online-schalter) and [Wintersingen](https://www.wintersingen.ch/abfallkalender-2027): GAF Entsorgungs- und Recyclingkalender 2027, same layout as Kaiseraugst, Wallbach and Zeiningen
- [Dittingen](https://www.dittingen.ch/verwaltung/online-schalter) and [Zwingen](https://www.zwingen.ch/dienstleistungen/27455): PDF calendars, the stations of Zwingen come from the calendar and the [website](https://www.zwingen.ch/sammelstellen)
- [Duggingen](https://www.duggingen.ch/verwaltung/abfall): rules and replacement dates from the website, station from [recycling-map.ch](https://recycling-map.ch/)
- [Anwil](https://www.anwil.ch/index.php?apid=8588918), [Känerkinden](https://www.kaenerkinden.ch/abfallentsorgung), [Seltisberg](https://www.seltisberg.ch/umwelt-wirtschaft/entsorgung): PDF leaflets
- [Schönenbuch](https://www.schoenenbuch.ch/verwaltung/dienstleistungen-a-z.html/41/service/368): PDF calendar and a separate PDF for the organic waste (its date 29.07. in the line of June is a typo for 29.06.)
- [Thürnen](https://www.thuernen.ch/_rte/dienst/15440) and [Zunzgen](https://www.zunzgen.ch/abfallfs): PDF calendars, stations from `/abfallorte` (i-web)
- Blauen, Brislach and Sissach list single collections in a table on the website ([Blauen](https://www.blauen.ch/abfalldaten), [Brislach](https://www.brislach.ch/abfalldaten), [Sissach](https://www.sissach.ch/abfalldaten), i-web, parsed with `openerzpy.parse_iweb`, older entries are kept from the cache). Waste and bulky goods are rules in the config files, the organic waste dates of Sissach come from the Übersichtskalender 2027 (PDF). The stations come from `/abfallorte`.

### Münchenbuchsee and Münsingen (Weblication)

`openerzpy/parse/parse_weblication.py` reads the Weblication list of the [Abfallkalender of Münchenbuchsee](https://www.muenchenbuchsee.ch/de/abfallwirtschaft/abfallkalender/) and [Münsingen](https://www.muensingen.ch/de/abfallwirtschaft/abfallkalender/) (scripts `csv/<region>/<region>.py`, dates from today only, older dates from the cache). Münchenbuchsee: the zones of the list (waste Monday/Friday, garden waste per zip code, paper Nord/Süd) are combined into the areas Nord/Süd × 3052/3053 and Diemerswil. Münsingen: areas Ost and West. The collection stations come from the websites.

### Worb, Nidau, Thierachern and Wohlen bei Bern (Weblication)

Scripts `csv/<region>/<region>.py` for the Weblication lists (dates from today only, older dates from the cache), collection stations from the websites (Nidau: from the leaflet PDF of the city):

- [Worb](https://www.worb.ch/de/abfallwirtschaft/abfallkalender/): areas Kreis 1 to 4, compared with the [Abfallweisung 2027](https://www.worb.ch/wAssets/docs/Wohnen-Arbeiten/Wohnen/Entsorgung/261027_worb_abfallweisung-2027_web.pdf) (PDF, also lists the streets per Kreis). The chipping service is a rule from the [Infoblatt](https://www.worb.ch/wAssets/docs/Wohnen-Arbeiten/Wohnen/Entsorgung/Infoblatt-Haeckseldienst.pdf).
- [Nidau](https://www.nidau.ch/de/abfallwirtschaft/abfallkalender/): areas Tour 1 to 3 (the streets per tour are not published). The monthly glass collection is included as `glass`.
- [Thierachern](https://www.thierachern.ch/de/abfallwirtschaft/abfallkalender/): household waste (every Wednesday) and special waste are missing in the list, they are rules from the [Abfuhrkalender 2027](https://www.thierachern.ch/wAssets/docs/Abfuhrkalender_2027.pdf).
- [Wohlen bei Bern](https://www.wohlen-be.ch/de/abfallwirtschaft/abfallkalender/): different markup, therefore with its own parser. The zones are mapped to 16 localities, plus «Grüngut Zone 9» for single addresses. Chipping service and special waste are rules from the calendar PDF.

### Bolligen, Büren an der Aare, Grindelwald, Heimberg and Kallnach

Rules from the calendars 2027 (PDF), collection stations from the same documents:

- [Bolligen](https://www.bolligen.ch/abfall): one calendar for the whole municipality.
- [Büren an der Aare](https://www.bueren.ch/de/Entsorgungsblatt-2027.pdf): one calendar for the whole municipality.
- [Grindelwald](https://www.gemeinde-grindelwald.ch/dienstleistung/abfallentsorgung/): 48 localities of the collection routes as areas, with different routes in the main and the intermediate season. «Bahnhof – Schwendi» is read as the stop Bahnhof Schwendi. The stations come from the map and have no street addresses.
- [Heimberg](https://www.heimberg.ch/verwaltung/abteilungen/abteilung-bau/tiefbau-und-betriebe/abfallentsorgung.html): scanned PDF with faulty OCR text, the dates were read from the rendered page.
- [Kallnach](https://kallnach.ch/leben-in-kallnach/kehricht-abfall): one calendar for Kallnach, Niederried and Golaten.

### Aarwangen, Kirchberg BE, Konolfingen, Lengnau BE, Schwarzenburg, Unterseen and Urtenen-Schönbühl

- [Aarwangen](https://www.aarwangen.ch/abfalldaten) (`csv/aarwangen/aarwangen.py`): i-web table with organic waste, paper, cardboard and the chipping service, waste and bulky goods as a [rule](https://www.aarwangen.ch/_rte/regelmaessigeranlass/1255).
- [Urtenen-Schönbühl](https://www.urtenen-schoenbuehl.ch/abfalldaten) (`csv/urtenen-schoenbuehl/urtenen-schoenbuehl.py`): i-web table, compared with the [Abfuhrplan 2027](https://www.urtenen-schoenbuehl.ch/_doc/7334536) (PDF), which also lists the dates for incombustibles.
- [Kirchberg BE](https://www.kirchberg-be.ch/abfalldaten): rules for organic waste compared with the i-web table, waste from the [Kehrichtflyer 2026](https://www.kirchberg-be.ch/_doc/6454196) and paper from the [calendar 2027 of Schwendimann AG](https://schwendimann.ch/entsorgung-kirchberg-be/), which also confirms the other dates. The chipping service 2027 is not published yet.
- [Konolfingen](https://www.konolfingen.ch/verwaltung/bau-2/abfall): rules from the Abfallkalender 2027 (PDF, dates only as colours and symbols in a grid).
- [Lengnau BE](https://www.lengnau.ch/themen/abfall/abfuhrkalender/): rules compared with the ICS file and the PDF calendar 2027. The glass collection is included as `glass`.
- [Schwarzenburg](https://www.schwarzenburg.ch/blog/online_schalter/abfallentsorgung/): rules from the website, the chipping service is published about one month in advance.
- [Unterseen](https://www.unterseen.ch/informationen/abfallentsorgung_unterseen.html): rules from the Abfallratgeber 2027 (PDF), areas Ost and West. Tschingeley 22-30 follows the calendar of `interlaken`.

### Brügg, Fraubrunnen, Huttwil, Jegenstorf, Neuenegg, Pieterlen, Sigriswil, Sumiswald and Vechigen

All dates are rules from the calendar 2027 of the municipality (PDF). The websites reset connections from the cloud environment, so the files have to be downloaded manually with a browser.

- [Brügg](https://www.bruegg.ch/): Abfallmerkblatt 2027 (dates) and Entsorgungsmerkblatt 2025 (stations).
- [Fraubrunnen](https://www.fraubrunnen.ch/): Abfallkalender 2027 (PDF) and one ICS file per Abfuhrkreis (A, B, C). The ICS files lack the chipping service in April, which is only in the PDF.
- [Huttwil](https://www.huttwil.ch/): Abfuhrkalender inkl. Abfallkonzept 2027, paper with the areas Städtlibezirk and the rest of the municipality.
- [Jegenstorf](https://www.jegenstorf.ch/): Abfallmerkblatt 2027, areas Jegenstorf und Ballmoos, Münchringen and Scheunen.
- [Neuenegg](https://www.neuenegg.ch/de/verwaltung/dienstleistungen/1_abfallentsorgung): Entsorgungsplan 2027, stations from [recycling-map.ch](https://recycling-map.ch/).
- [Pieterlen](https://www.pieterlen.ch/): Recyclingkalender 2027.
- [Sigriswil](https://www.sigriswil.ch/): Abfallentsorgungsblatt 2027. On the day of the Käseteilet (September) waste is collected one day earlier outside of Gunten and Merligen.
- [Sumiswald](https://www.sumiswald.ch/de/abfallwirtschaft/abfallkalender): Abfallkalender 2027. The waste dates of the outer districts (Horn/Riedbad, Lüdern) are only marked by the cell colour.
- [Vechigen](https://www.vechigen.ch/): Einlageblatt 2027 (dates) and Abfallmerkblatt 2027 (zones, drop-off days, stations).

### Adelboden, Ins, Kehrsatz, Langnau im Emmental, Lützelflüh, Oberdiessbach and Uetendorf

All dates are rules from the calendar 2027 of the municipality (PDF), the stations come from the same documents. The websites reset connections from the cloud environment or block them, so the files have to be downloaded manually with a browser.

- [Adelboden](https://www.3715.ch/public/upload/assets/2123/Kehricht-Info%202027.pdf?fp=1): Kehricht-Info 2027 with three waste routes as areas.
- Ins: weekly rule from the [website](https://www.ins.ch/de/verwaltung/dienstleistungen/detail/detail.php?i=2) (undated, assumed for 2027), stations from the [Abfallinformation](https://www.ins.ch/wAssets/docs/dokumente/Abfallinformation.pdf) of 2018.
- [Kehrsatz](https://www.kehrsatz.ch/public/upload/assets/3712/Abfallkalender%202027.pdf?fp=1795685370735): Abfallkalender 2027.
- Langnau im Emmental: [brochure](https://www.langnau-ie.ch/public/upload/assets/5026/Kehrichtentsorgung%202027%20Brosch%C3%BCre%20Gh%C3%BCderfr%C3%A4sserli.pdf?fp=2) and [Abfallkalender 2027](https://www.langnau-ie.ch/public/upload/assets/5027/Abfallkalender%202027.pdf?fp=1), areas by collection day (Tuesday, Thursday).
- [Lützelflüh](https://www.luetzelflueh.ch/de/verwaltung/dokumente/dokumente/Abfallmerkblatt-2027.pdf): Abfall-Merkblatt 2027. The drop-off week in April takes place at several locations, which are announced later.
- [Oberdiessbach](https://www.oberdiessbach.ch/public/upload/assets/2013/Abfallmerkblatt%202027.pdf?fp=1): Abfallmerkblatt 2027, a calendar of symbols. The text layer contains hidden calendars of earlier years, so read the rendered page only.
- [Uetendorf](https://www.uetendorf.ch/public/upload/assets/4192/Abfallkalender%202027.pdf?fp=2): Abfallkalender 2027 with three areas.

### Bätterkinden, Grosshöchstetten, Port, Roggwil BE, Stettlen, Studen BE and Thunstetten

Rules from the calendars 2027, compared with the tables of the website where there is one:

- [Bätterkinden](https://www.baetterkinden.ch/inhalte/4-Gemeindeverwaltung/Dienstleistung/Abfall/Abfuhrplan_2027.pdf): Abfuhrplan 2027 (PDF).
- [Grosshöchstetten](https://www.grosshoechstetten.ch/abfalldaten): i-web table, areas Grosshöchstetten and Schlosswil, stations from [/abfallorte](https://www.grosshoechstetten.ch/abfallorte).
- [Port](https://www.port.ch/_doc/7389775): calendar 2027 (PDF) and [/abfalldaten](https://www.port.ch/abfalldaten), stations from [/abfallorte](https://www.port.ch/abfallorte).
- [Roggwil BE](https://www.roggwil.ch/_doc/7407337): calendar 2027 (PDF) and [/abfalldaten](https://www.roggwil.ch/abfalldaten), stations from [/abfallorte](https://www.roggwil.ch/abfallorte).
- [Stettlen](https://www.stettlen.ch/abfalldaten): i-web table with the detail pages.
- [Studen BE](https://www.studen.ch/index.php?apid=1561440477&apparentid=352264948): waste calendar of the website, stations from the [collection point page](https://www.studen.ch/index.php?apid=48289527).
- [Thunstetten](https://www.thunstetten.ch/abfalldaten): i-web table and Entsorgungsmerkblatt.

### Schwendimann AG (Kanton Bern)

The disposal company [Schwendimann AG](https://schwendimann.ch/) publishes the calendars of about 30 municipalities around Bern. The pages `https://schwendimann.ch/entsorgung-<municipality>/` contain all dates of the year as JSON in the page source, some also link a PDF. The dates are maintained as rules in the config files:

- [Moosseedorf](https://schwendimann.ch/wp-content/uploads/Moosseedorf_Abfallkalender_Abfallmerkblatt-2027.pdf): calendar and leaflet 2027 (PDF).
- [Schüpfen](https://schwendimann.ch/wp-content/uploads/Schuepfen_Abfallkalender_Abfallmerkblatt-2027.pdf): calendar and leaflet 2027 (PDF), identical to the [app of the municipality](https://m.schuepfen.ch/index.php?apid=13372465) (anthrazit), areas Dorf and Aussendörfer.
- [Zollikofen](https://www.zollikofen.ch/abfalldaten): rules and the paper dates 2027 (PDF) of the municipality, chipping service from [Schwendimann](https://schwendimann.ch/entsorgung-zollikofen/), stations from [/abfallorte](https://www.zollikofen.ch/abfallorte). Areas Oberer and Unterer Gemeindeteil, the parity of the calendar weeks for paper can change every year.
- [Aefligen](https://schwendimann.ch/entsorgung-aefligen/): stations from the [leaflet 2027](https://www.aefligen.ch/inhalte/dateien/05_Verwaltung/Schalter/2026_Gemeinde_Aefligen_Kehrichtmerkblatt_2027.pdf) of the municipality.
- [Ersigen](https://schwendimann.ch/entsorgung-ersigen/): areas Ersigen and Niederösch/Oberösch, stations from recycling-map.ch.
- [Meikirch](https://schwendimann.ch/entsorgung-meikirch/): compared with the [table](https://www.meikirch.ch/abfalldaten) of the municipality, stations from [/abfallorte](https://www.meikirch.ch/abfallorte).
- [Rumendingen](https://schwendimann.ch/entsorgung-rumendingen/): compared with the documents of the [municipality](https://www.rumendingen.ch/abfall), no collection station of its own (Wynigen is used).
- [Wengi](https://schwendimann.ch/entsorgung-wengi-b-bueren/): compared with the [calendar 2027](https://wengi-be.ch/wp-content/uploads/2026/12/Abfallkalender-2027.pdf) (PDF) of the municipality, stations from its [website](https://wengi-be.ch/abfallentsorgung/).
- [Iffwil](https://schwendimann.ch/entsorgung-iffwil/), [Kernenried](https://schwendimann.ch/entsorgung-kernenried/) and [Zuzwil BE](https://schwendimann.ch/entsorgung-zuzwil/): page and PDF of Schwendimann AG, including the stations.
- [Bäriswil](https://schwendimann.ch/entsorgung-baeriswil/), [Grossaffoltern](https://schwendimann.ch/entsorgung-grossaffoltern/), [Hindelbank](https://schwendimann.ch/entsorgung-hindelbank/), [Kirchlindach](https://schwendimann.ch/entsorgung-kirchlindach/), [Krauchthal](https://schwendimann.ch/entsorgung-krauchthal/), [Mattstetten](https://schwendimann.ch/entsorgung-mattstetten/) and [Rapperswil BE](https://schwendimann.ch/entsorgung-rapperswil-be/): the websites of the municipalities reset connections from the cloud environment, so the dates are not compared with them. The stations come from Schwendimann AG and, for Hindelbank, Kirchlindach, Krauchthal and Rapperswil BE, from recycling-map.ch.

### Further municipalities in the canton of Bern (2027)

Rules in `config/regions/<region>.yml` unless noted otherwise:

- [Deisswil](https://schwendimann.ch/entsorgung-deisswil/) and [Wiggiswil](https://schwendimann.ch/entsorgung-wiggiswil/): dates from the page source of Schwendimann AG, household waste only once a month. The collection point (brings, Münchenbuchsee) is outside of the municipalities.
- Koppigen and Willadingen: common [i-web table](https://www.koppigen.ch/abfalldaten) with all dates of the year. Station from [/abfallorte](https://www.koppigen.ch/abfallorte), none for Willadingen.
- [Ringgenberg](https://www.ringgenberg.ch/abfalldaten), [Wynigen](https://www.wynigen.ch/abfalldaten) and [Zweisimmen](https://www.zweisimmen.ch/abfall): single collections from the i-web table (script with cache, parsed with `openerzpy.parse_iweb`), waste and bulky goods as rules; Wynigen with the dates of the [Abfallkalender 2027](https://www.wynigen.ch/_doc/7425826) (PDF).
- Frutigen: weekdays from the [Abfuhrplan Kehricht](https://www.frutigen.ch/wAssets/docs/Bauverwaltung/Abfuhrplan-Kehricht.pdf) and the leaflet Kehricht-Info 2026 (PDF), both without dates. Replacement dates and the paper collections are only published in the local gazette (Anzeiger).
- [Hilterfingen](https://hilterfingen.ch/themen/wohnen-arbeiten/infrastruktur/abfallentsorgung): calendar 2027 as PDF and iCalendar, compared with each other.
- [Oberhofen am Thunersee](https://www.oberhofen.ch/verwaltung/bauwesen/abfall): calendar 2027 (PDF), waste twice a week from April to October.
- [Riggisberg](https://www.riggisberg.ch/de/verwaltung/dienstleistungen/abfall_kehricht): three PDFs (calendar, organic waste in Rümligen, waste at Gurnigelbad and Laas).
- [Toffen](https://www.toffen.ch/_docn/7376155/Abfallmerkblatt_2027.pdf), [Rüegsau](https://www.ruegsau.ch/inhalte/Verwaltung/Onlineschalter/uebrige/Abfallmerkblatt_ab_2027.pdf) and [Signau](https://www.signau.ch/verwaltung/abfallentsorgung): leaflets 2027 (PDF).
- [Madiswil](https://www.madiswil.ch/abfall): graphical Entsorgungsplan 2027 (PDF) with two alternating waste routes, read from the cell colours.
- [Lauterbrunnen](https://www.lauterbrunnen.ch/aktuellesinformationen/3094492): Abfallkalender 2027 (PDF) with one plan per district, three areas in Wengen according to the waste tours.

### Belp, Interlaken, Ittigen, Langenthal, Muri bei Bern and Spiez

Rules from the calendars 2027 (PDF), several of them only graphical, so the dates were read from the rendered pages or the cell colours and compared with the generated dates:

- [Belp](https://www.belp.ch/de/verwaltung/dienstleistungen/60_abfallentsorgung): Kreis A (waste on Wednesday), Kreis B (Thursday) and «Sonderregelung» (Friday), paper, cardboard and plastic with the dates of the PDF. Belpberg is not included.
- [Interlaken](https://www.interlaken-gemeinde.ch/download/pictures/ec/urij396fkgtehflcsk7k6thbclz51a/abfallkalender_2027.pdf): image PDF, areas Ost and West, paper collected by clubs.
- [Ittigen](https://www.ittigen.ch/_doc/7418095): Kreis 1 and 2, the parity of the calendar weeks for paper can change every year.
- [Langenthal](https://www.langenthal.ch/_doc/7323655) with a separate calendar for [Unter- and Obersteckholz](https://www.langenthal.ch/_doc/7323661): waste routes 1–3 and paper per school district are two independent divisions (areas), paper and cardboard cross-checked with the i-web table `/abfalldaten`.
- [Muri bei Bern](https://www.muri-guemligen.ch/public/upload/assets/6685/20261210_Wertstoffkalender_2027_DE.pdf): paper and cardboard per area (Muri, Gümligen).
- [Spiez](https://www.spiez.ch/de/verwaltung/dokumente/dokumente/Abfallkalender_2027.pdf): Kreis 1 and 2 for household waste, the waste type is only given by the cell colour.

The streets are not assigned to the areas. The collection stations come from the PDFs and the i-web lists `/abfallorte` (Ittigen, Langenthal).

### Chêne-Bougeries, Plan-les-Ouates and Versoix

Rules from the calendriers 2027 (PDF) of [Chêne-Bougeries](https://chene-bougeries.ch/download/297/proprete-et-dechets/88937/calendrier-des-levees-des-dechets-2027.pdf), [Plan-les-Ouates](https://www.plan-les-ouates.ch/files/sites/default/files/misc/calendrier_2027.pdf) and [Versoix](https://www.versoix.ch/media/document/2/calendrier-2027-def_.pdf) (Versoix only collects garden waste, bulky goods and metal at the door). The glass collection of Chêne-Bougeries and Plan-les-Ouates is included as `glass`. The écopoints come from the SITG layer `GOL_DECHETTERIE` (`csv/ge-communes/ge_communes_stationen.py`, run manually, also for Le Grand-Saconnex).

### Le Grand-Saconnex and Le Mont-sur-Lausanne

Rules from graphical PDF calendars, read with pdfplumber and compared day by day: [Le Grand-Saconnex](https://www.grand-saconnex.ch/sites/default/files/documents/calendrier-des-dechets-2027-web.pdf) (colour table, garden and kitchen waste as `organic`, bulky goods on the first Wednesday) and [Le Mont-sur-Lausanne](https://www.lemontsurlausanne.ch/fileadmin/documents/Tous_documents/4_Le_Mont_officiel/4.5_Services_communaux/4.5.9_SENV/calendrier-dechets-a5_2027_WEB.pdf) (icons, with the five mobile déchèteries as `mobile`, glass as `glass`). Stations: the 8 écopoints of Le Grand-Saconnex from SITG, Le Mont-sur-Lausanne from [lemontsurlausanne.ch/dechets](https://www.lemontsurlausanne.ch/dechets).

### Aigle, Prilly and Ecublens VD

Rules from the 2027 PDFs of [Aigle](https://www.aigle.ch/data/dataimages/Upload/Commune-Aigle-DEP-20261116-001-RVB-web.pdf) (brochure p. 4, four areas, no stations: the eco-points are only on a map), [Prilly](https://www.prilly.ch/fileadmin/ville_de_prilly/ENE/D%C3%A9chets/261123-RECYCLE-PRILLY-A3.pdf) (Nord/Sud) and [Ecublens](https://www.ecublens.ch/images/stories/Greffe/documents/Dechets/2027/Recyclo_2027_calendrier_collecte_dechets.pdf) (Zone 1/2). In Prilly and Ecublens the waste types are coloured circles, read from the PDF colours and positions. Glass is collected every second week in Prilly and Ecublens (`glass`). Christmas trees, bulky goods on request and the mobile déchèteries are left out. Stations: 7 points de collecte (Prilly) and 2 écopoints (Ecublens).

### Further municipalities in Vaud

Rules from the 2027 calendars of the municipalities, read by colour or symbol where the PDF is graphical. Glass is included for Echandens, Lutry (only the quarter Taillepied, in the area Sud), Morges and Saint-Sulpice. Christmas trees and collections on request are left out:

- Chardonne: [calendar](https://www.chardonne.ch/wp-content/uploads/2026/12/INFO-DECHETERIE-2027WEB.pdf), stations from the [website](https://www.chardonne.ch/gestion-des-dechets/) (only glass and PET are stated)
- Chavannes-près-Renens: [calendar](https://www.chavannes.ch/images/pdf/Pages_de_261123-RECYCLE-CHAVANNES-A3-calendrier2027.pdf) (`robots.txt` disallows `/images/`, download the PDF manually), station from [recycling-map.ch](https://recycling-map.ch/)
- Corsier-sur-Vevey: [guide and calendar](https://corsier-sur-vevey.ch/wp-content/uploads/bsk-pdf-manager/2026/12/Calendrier-ramassage_2027.pdf), stations from the guide and the communal directive. The intercommunal déchèterie de Praz-Libon (also for Chardonne) is listed here.
- Echallens: [leaflet](https://www.echallens.ch/images/Zero_d%C3%A9chets_-_Newsletters/Depliant-2027-Echallens_WEB.pdf) with the rules in words (`robots.txt` disallows `/images/`, download the PDF manually), stations from the leaflet without the glass containers, which are only on a map
- Echandens: list of dates on the [website](https://echandens.ch/vivre-a-echandens/dechets-environnement-energie) (it has no waste collection on 31.03.), station from the same page
- Echichens: one calendar per village on the [website](https://www.echichens.ch/infosdechets), the villages are the areas; Colombier and St-Saphorin-sur-Morges have containers for waste without dates
- Lutry: [Plan de ramassage](https://www.lutry.ch/fileadmin/user_upload/Documents_services/Travaux_et_Domaines/lutry_dechets_2027_web.pdf) (sectors Nord, Sud and Bourg), stations from the same PDF
- Morges: one graphical calendar per zone (A to D) on the [website](https://www.morges.ch/vivre-a-morges/trier-ses-dechets/gerer-et-trier-ses-dechets-proprete-urbaine-200984) (`robots.txt` disallows Claude, download the PDFs manually). The «zones ecopoint» only have the organic waste collection, the city centre also paper and cardboard. Stations from [recycling-map.ch](https://recycling-map.ch/), the other eco-points are only on the map of the zones, without addresses.
- Orbe: [calendar](https://www.orbe.ch/images/documents/Services_techniques/Calendrier_InfoD%C3%A9chets_2027.pdf) (`robots.txt` disallows `/images/`, download the PDF manually), stations from the same PDF, addresses and waste types of the déchetterie from [recycling-map.ch](https://recycling-map.ch/)
- Saint-Sulpice VD: [calendar](https://www.st-sulpice.ch/fileadmin/documents/st-sulpice.ch/pdf/Voirie-D%C3%A9chets/261130_info-d%C3%A9chets_-_calendrier.pdf), stations from the leaflet on the [website](https://www.st-sulpice.ch/prestations-a-la-population/collecte-des-dechets). The organic waste collection on 05.10. follows the printed rule, the symbol is missing in the grid.

### Spreitenbach, Rothrist and Zofingen

Rules from the 2027 PDFs of [Spreitenbach](https://www.spreitenbach.ch/fileadmin/00_website/07_Verwaltung/Werke/Abfallentsorgung_Flyer_2027.pdf) (Heitersberg and the rest of the municipality; the server needs a browser user agent), [Rothrist](https://www.rothrist.ch/_doc/7344385) (Nord/Süd) and [Zofingen](https://www.zofingen.ch/public/upload/assets/20150/Abfallkalender_2027.pdf) (Zone 1, Zone 2 and Bottenstein, monthly grid read by colour). Rothrist and Zofingen use the holidays of the reformed district of Zofingen. The collection stations come from the PDFs.

### Canton of St. Gallen: further regions for 2027

- KVR (Rheintal): `au-sg`, `balgach`, `berneck`, `diepoldsau`, `eichberg`, `marbach-sg`, `oberriet`, `rebstein`, `rheineck`, `ruethi-sg` and `st-margrethen` are rule configs from the KVR Abfallpläne (see the section "Widnau and Altstätten (KVR)"). The collection stations come from the plans and the municipality pages on [kvr.swiss](https://www.kvr.swiss/). In the plan of Oberriet some weekdays do not match the printed dates (scrap metal, paper in the Berggebiet); the printed dates are used.
- `walenstadt` ([table](https://www.walenstadt.ch/abfalldaten)) and `wartau` ([table](https://www.wartau.ch/abfalldaten)): scripts reading the i-web tables, older dates from the cache.
- `flums`: script for the [i-web table](https://www.flums.ch/abfalldaten) (garden waste, cardboard, paper, scrap metal), waste and bulky goods as rules from the [yearly plan](https://www.flums.ch/_docn/6460874/Abfallplan_2026.pdf) (valid for 2027 despite the file name).
- `mels`: rules from the [Abfallkalender 2027](https://www.mels.ch/_doc/7426717) and [Entsorgungskalender 2027](https://www.mels.ch/_doc/7426720).
- `sargans`: rules from the [Entsorgungskalender 2027](https://www.sargans.ch/_doc/7426543).
- `quarten`: rules and stations from the [Entsorgungskalender 2027](https://www.quarten.ch/_docn/7421779/Entsorgungskalender_Quarten_Einzelseiten_2027.pdf) (PDF, the collections are symbols in the yearly grid), Quinten as separate area.
- `buchs-sg`: rules from the [Abfallkalender 2027](https://buchs-sg.ch/wp-content/uploads/2026/12/Stadt-Buchs-Abfallkalender-2027.pdf), checked against the [dates on the website](https://buchs-sg.ch/abfallkalender/).
- `sennwald`: rules from the [Entsorgungsplan 2027](https://www.sennwald.ch/_doc/7386733), special tours as separate areas.
- `eschenbach-sg`: rules from the [Abfallkalender 2027](https://www.eschenbach.ch/_doc/7439632), checked against the [i-web table](https://www.eschenbach.ch/abfallsammlungen).
- `bad-ragaz`: rules from the [Abfallkalender 2027 with leaflet](https://www.badragaz.ch/_doc/7392214) (image PDF, read from the rendered pages), including the stations.
- `benken-sg`: rules from the i-web table [/abfallsammlung](https://www.benken.ch/abfallsammlung), areas Benken and Doggen (Doggen only has some of the green waste dates). Stations from [/abfallorte](https://www.benken.ch/abfallorte) and the calendar 2026.
- `gommiswald`: rules and stations from the [website](https://gommiswald.ch/infos/entsorgung/), two areas for green waste.
- `kaltbrunn`: rules and stations from the calendar 2027 (PDF), linked on the [website](https://www.kaltbrunn.ch/verwaltung/abfall).
- `pfaefers`: rules and stations from the [Kehricht-Abfuhrplan 2027](https://www.pfaefers.ch/_doc/7368415) (PDF).
- `schmerikon`: rules and stations from the [Abfallkalender 2027](https://www.schmerikon.ch/_doc/7405087) (PDF), waste collections on public holidays are cancelled.
- `sevelen`: rules from the [Entsorgungs-Kalender 2027](https://www.sevelen.ch/_doc/7268908) (PDF), stations also from [/abfallorte](https://www.sevelen.ch/abfallorte).
- `steinach`: rules and stations from the [Abfall-Info 2027](https://steinach.ch/download/abfallinfo-2027/) (PDF), area Aussengebiete with waste only on the 1st and 3rd Thursday. Listed in the A-Region app, but without data there.
- `vilters-wangs`: rules from the [Entsorgungskalender 2027](https://www.vilters-wangs.ch/_doc/7418827) (PDF), Wednesday for Wangser- and Vilterserberg from the website, stations also from [/abfallorte](https://www.vilters-wangs.ch/abfallorte).
- `wildhaus-alt-st-johann`: rules and stations from the [Abfallmerkblatt 2027](https://www.wildhaus-altstjohann.ch/public/upload/assets/3236/Abfallmerkblatt%202027.pdf?fp=2) (PDF, the website blocks requests from the cloud environment). Waste goes to Moloks at any time or to private chip containers, Monday is derived from the replacement dates.
- `gams`: rules from the [Entsorgungskalender 2026](https://www.gams.ch/public/upload/assets/6937/Entsorgungskalender%202026_acrobat.pdf?fp=1767003019988) carried over to 2027, dates for the remote areas from [Kehrichtabfuhr 2027](https://www.gams.ch/public/upload/assets/7467/Kehrichtabfuhr%202027%2C%20Internet.pdf?fp=1) (PDF, the website blocks requests from the cloud environment). Stations from the calendar.

### ZAB Bazenheid: Abfall-Agenden (Wil and Toggenburg, SG)

`buetschwil-ganterschwil`, `degersheim`, `ebnat-kappel`, `jonschwil`, `kirchberg-sg`, `lichtensteig`, `luetisburg`, `mosnang`, `neckertal`, `nesslau`, `niederbueren`, `niederhelfenschwil`, `oberbueren`, `oberuzwil`, `wattwil` and `zuzwil-sg` are rule configs from the Abfall-Agenden 2027 (PDFs) of the Zweckverband Abfallverwertung Bazenheid, all linked on [zab.ch/sammelstellen](https://zab.ch/sammelstellen/). Household waste goes to underground containers, so the weekly tours are `bulky_goods` (separate tours as areas). The collection stations come from the last page of each agenda. The monthly columns of the tables can only be read by x-position, and the text layer is shifted in places: always compare with the rendered page. `flawil`, `uzwil`, `gossau-sg` and `wil-sg` use other sources.

### Widnau and Altstätten (KVR)

Rules from the KVR Abfallpläne (text PDFs, `kvr.swiss/images/ap<year>/AP_<Gemeinde>_<year>.pdf`): [Widnau](https://www.kvr.swiss/images/ap2027/AP_Widnau_2027.pdf) (one area) and [Altstätten](https://www.kvr.swiss/images/ap2027/AP_Altstaetten_2027.pdf) (12 combined areas from the tours, paper districts and garden waste zones). The collection stations come from the i-web list `/abfallorte`.

### Möhlin and Rheinfelden (GAF)

The GAF app (anthrazit, [m.abfall-gaf.ch](https://m.abfall-gaf.ch)) has one ICS per tour (`/appl/ical.php?apid=<id>`) with dates from today only. `csv/gaf/gaf.py` reads them for `moehlin` (Nord/Süd) and `rheinfelden` (Sektor A, Sektor B und Augarten, Sektor C), removes cancelled holiday dates still in the feeds and keeps older dates from the cache. Bulky goods are collected with the household waste. The server throttles (429), so `.github/refresh_intervals.yml` limits a download to once a week. The collection stations come from the PDF calendars and the app.

### Canton of Schwyz: further regions for 2027

The CSV files are generated from the config files in `config/regions/`, `schuebelbach` additionally uses a script. The stations come from the same sources unless noted otherwise.

- `alpthal`: rules and stations from the [website of the municipality](https://www.alpthal.ch/abfallentsorgung), there is no yearly calendar.
- `altendorf`: [Merkblatt zur Entsorgung 2027](https://www.altendorf.ch/public/upload/assets/6092/web_Altendorf_Abfallplan_2027.pdf?fp=1) (PDF), checked against the ICS file of the municipality.
- `einsiedeln`: rules from [«Güsel auf einen Blick»](https://www.einsiedeln.ch/libraries.files/GueselBlick.pdf) and the [list of routes](https://www.einsiedeln.ch/?page=347), paper and chipping service from the [Infoblatt 2027](https://www.einsiedeln.ch/libraries.files/Infoblatt_Kerhrichtentsorgung.pdf). 11 areas (villages and parts of Einsiedeln). Stations from the [website](https://www.einsiedeln.ch/?page=298).
- `oberiberg`: [Abfallkalender 2027](https://www.oberiberg.ch/libraries.files/Abfallkalender_2027.pdf) (PDF).
- `reichenburg`: [Entsorgungsmerkblatt 2027](https://www.reichenburg.ch/public/upload/assets/3568/Entsorgungsmerkblatt%202027.pdf?fp=2) (PDF), checked against the dates on the [ZAM website](https://z-a-m.ch/reichenburg/).
- `schuebelbach`: paper, cardboard, Christmas trees and the winter dates for organic waste come from the [i-web table](https://www.schuebelbach.ch/abfalldaten) (`csv/schuebelbach/schuebelbach.py`), waste, bulky goods and organic waste from April to October are rules, checked against the [Entsorgungsmerkblatt 2027](https://www.schuebelbach.ch/_docn/7331554/Entsorgungsmerkblatt_2027.pdf). Haslenboden and Eisenburg as separate area. Stations from [/abfallorte](https://www.schuebelbach.ch/abfallorte).
- `tuggen`: [Entsorgungskalender 2027](https://www.tuggen.ch/public/upload/assets/2073/Entsorgungskalender%202027.pdf?fp=1) and [Entsorgungsmerkblatt](https://www.tuggen.ch/public/upload/assets/2080/Entsorgungsmerkblatt.pdf?fp=1) (PDF).
- `wangen-sz`: two ICS files of the municipality (wangensz.ch), Siebnen-Wangen as separate area for paper and cardboard (collected together). Stations from the Merkblatt 2026 on the [ZAM website](https://z-a-m.ch/wangen/).

The websites of Altendorf, Reichenburg, Tuggen and Wangen don't allow automated downloads, the files have to be downloaded manually.

### Hochdorf and Lachen

Rules from the [Entsorgungsplan 2027](https://www.hochdorf.ch/public/upload/assets/12809/Entsorgungsplan%202027.pdf?fp=1) of Hochdorf (areas Ost and West, separated by the railway) and the [Entsorgungs-Merkblatt 2027](https://www.lachen.ch/public/upload/assets/3435/Entsorgungs-Merkblatt%202027.pdf?fp=1) of Lachen (Oberdorf, Dorfzentrum, Biberzelten/Ennet Aa; the Dorfzentrum is in both waste tours). The collection stations come from the PDFs.

### Municipalities of the district of Dielsdorf

The municipalities of the district of Dielsdorf publish a yearly waste calendar, mostly as PDF.
The data is transferred manually into rules in the config files:

- Bachs: [Entsorgungskalender 2027](https://www.bachs.ch/wp-content/uploads/2026/11/202611_Entsorgungskalender_2027_Bachs.pdf) (graphical PDF, dates read from the symbols), [`bachs.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bachs.yml)
- Buchs ZH: [collection table](https://www.buchs-zh.ch/abfalldaten) with the rules and single dates (i-web), [`buchs-zh.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buchs-zh.yml)
- Dänikon: [Entsorgungskalender 2027](https://www.daenikon.ch/public/upload/assets/1257/Entsorgungskalender%202027%20der%20Gemeinde%20D%C3%A4nikon.pdf) (PDF), [`daenikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/daenikon.yml)
- Dielsdorf: [Abfallkalender 2027](https://www.dielsdorf.ch/_doc/7376653) (PDF, waste in zones A and B), [`dielsdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dielsdorf.yml)
- Neerach: [Abfallkalender 2027](https://www.neerach.ch/public/upload/assets/3651/Abfallkalender%202027.pdf) (PDF), [`neerach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/neerach.yml)
- Niederhasli: Entsorgungskalender 2027 as [brochure](https://www.niederhasli.ch/_doc/7412887) and [agenda](https://www.niederhasli.ch/_doc/7412890) (PDF, waste in the tours Nord and Süd), [`niederhasli.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niederhasli.yml)
- Niederweningen: [Abfallkalender 2027](https://www.niederweningen.ch/public/upload/assets/1739/Abfallkalender%202027.pdf) (graphical PDF, dates read from the colours), [`niederweningen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niederweningen.yml)
- Rümlang: [Abfallkalender 2027](https://www.ruemlang.ch/_doc/7412275) (PDF), [`ruemlang.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/ruemlang.yml)
- Schleinikon: [Abfallkalender 2027](https://www.schleinikon.ch/_doc/7423594) (PDF, dates read from the colours), [`schleinikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schleinikon.yml)
- Stadel: [Abfallkalender 2027](https://www.stadel.ch/_doc/7411993) (PDF), [`stadel.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/stadel.yml)
- Weiach: [Abfallkalender 2027](https://www.weiach.ch/public/upload/assets/3611/2027_Abfallkalender_Weiach.pdf) (PDF), [`weiach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/weiach.yml)

The collection stations are taken from the calendars or the lists of collection points (`/abfallorte`) on the municipality websites.

### Regensdorf

Regensdorf publishes two ICS files (tours Nord and Süd) and a PDF in the service [«Entsorgungskalender»](https://www.regensdorf.ch/_rtr/dienst_11209) on the municipality website.
The script [`regensdorf.py`](https://github.com/metaodi/openerz/blob/main/csv/regensdorf/regensdorf.py) reads the ICS files (the document ids change every year).
The collection stations are taken from the [list of collection points](https://www.regensdorf.ch/abfallorte).

### Höri, Nürensdorf, Rorbas and Kloten

The municipalities of the district of Bülach publish a yearly waste calendar as PDF:
[Höri](https://www.hoeri.ch/public/upload/assets/992/Abfallkalender%202027.pdf?fp=1),
[Nürensdorf](https://www.nuerensdorf.ch/public/upload/assets/3779/Abfallkalender%202027.pdf?fp=1794989320017),
[Rorbas](https://www.rorbas.ch/abfallbewirtschaftung) and
[Kloten](https://www.kloten.ch/_doc/7393546) (brochure «Entsorgung + Recycling 2027», Nord and Süd).
The data is transferred manually into rules in the config files
[`hoeri.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hoeri.yml),
[`nuerensdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/nuerensdorf.yml),
[`rorbas.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/rorbas.yml) and
[`kloten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/kloten.yml).

### Bülach

Bülach publishes two ICS calendars (Ost and West) via [eventfrog.ch](https://www.buelach.ch/entsorgung-versorgung/69790); the parameter `addId=6663904187270590577` is needed to include paper, special waste and the chipping service.
The script [`buelach.py`](https://github.com/metaodi/openerz/blob/main/csv/buelach/buelach.py) reads them. The stations come from the collection point plan in the [Entsorgungskalender](https://www.buelach.ch/_docn/6346172/Entsorgungskalender_2026.pdf).

### Dietlikon

Dietlikon lists the collections on a [website](https://www.dietlikon.ch/infrastruktur-wirtschaft/arbeit/abfall-recycling/abfallsammlungen.html/324) (GOViS) and publishes a yearly Recyclingkalender as PDF.
The data is transferred manually into rules in the config file [`dietlikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dietlikon.yml). The stations come from recycling-map.ch.

### Schöfflisdorf

Schöfflisdorf lists the collections of organic waste (in winter), paper, cardboard, special waste and the chipping service in a [table on the municipality website](https://www.schoefflisdorf.ch/sammeltage) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache. Time and place of the special waste collections are read from the detail page of each event.
The weekly collections (waste and bulky goods every Wednesday, organic waste every Tuesday from March to November) are generated from rules in the config file [`schoefflisdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schoefflisdorf.yml), based on the common [Abfallkalender](https://www.schoefflisdorf.ch/_docn/6367358/Abfallkalender_2026.pdf) of Schöfflisdorf and Oberweningen.

### Schlieren

Schlieren publishes the collection dates in its municipality app ([m.schlieren.ch](https://m.schlieren.ch), category «Sammeltage»).
Every category has an ICS feed (`https://m.schlieren.ch/appl/ical.php?apid=<id>`), waste, organic waste and cardboard per area (`West` and `Ost`).
The feeds only contain collections from today on, older entries are kept from the cache. Bulky goods are collected together with the household waste.
The script to generate the CSV is `schlieren.py`.

### Oberengstringen

Oberengstringen lists the collections of organic waste, cardboard, paper and the chipping service in a [table on the municipality website](https://www.oberengstringen.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (every Friday, with replacement dates for holidays) and special waste are generated from rules in the config file [`oberengstringen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberengstringen.yml), based on the [Entsorgungskalender 2027](https://www.oberengstringen.ch/_doc/7334560).

### Birmensdorf

Birmensdorf lists the collections of organic waste, paper, cardboard and special waste in a [table on the municipality website](https://www.birmensdorf.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (every Thursday) are generated from rules in the config file [`birmensdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/birmensdorf.yml).
The replacement date for Ascension 2027 is missing until the Abfallkalender 2027 is published.

### Urdorf

Urdorf lists the collections of paper and cardboard, metal and special waste in a [table on the municipality website](https://www.urdorf.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`); the plastic collection is ignored.
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (area `Ost` every Tuesday, area `West` every Friday), organic waste (every Thursday) and the cardboard container (Wednesday of odd weeks) are generated from rules in the config file [`urdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/urdorf.yml), based on the [Abfallkalender 2026](https://www.urdorf.ch/_docn/6363257/Abfallkalender_2026.pdf).

### Volketswil

Volketswil publishes [ICS files per year and Abfuhrkreis](https://www.volketswil.ch/alltag-und-gesellschaft/abfall-und-recycling.html/401) (Abfuhrkreis 1, 2 and 3+4).
The script [`volketswil.py`](https://github.com/metaodi/openerz/blob/main/csv/volketswil/volketswil.py) reads the links to the `*_Abfuhrkreis*.ics` files from this page.
Only waste and bulky goods differ between the areas (`1`, `2`, `3` and `4`), all other collections are the same in the whole municipality (empty area).

### Rickenbach ZH

Rickenbach ZH lists all collections (waste, organic waste, paper and cardboard, chipping service and special waste) in the [Abfallkalender on the municipality website](https://www.rickenbach-zh.ch/de/abfallwirtschaft/abfallkalender/) (CMS Weblication, one ICS file per entry).
The script [`rickenbach-zh.py`](https://github.com/metaodi/openerz/blob/main/csv/rickenbach-zh/rickenbach-zh.py) reads the list from the HTML page; it only contains collections from today on, older entries are kept from the cache.
Bulky goods are collected with the waste, paper and cardboard on the same day.
The stations are taken from the [Merkblatt Abfallwesen 2027](https://www.rickenbach-zh.ch/de/verwaltung/dokumente/dokumente/Gesundheit-Umwelt/Merkblatt-Abfallwesen-2027.pdf).

### Seuzach

Seuzach lists the collections of paper and cardboard, the chipping service, special waste and the single dates of the organic waste collection (winter months, restart in March, replacement dates for holidays) in a [table on the municipality website](https://www.seuzach.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (every Tuesday) and the weekly organic waste collection (every Monday from March to November) are generated from rules in the config file [`seuzach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/seuzach.yml), based on the [Recyclingkalender 2027](https://www.seuzach.ch/_docn/7389679/Recyclingkalender_2027.pdf).
The stations are taken from the [collection points on the municipality website](https://www.seuzach.ch/abfallorte).

### Elsau

Elsau lists the collections of paper and cardboard, the chipping service and special waste in a [table on the municipality website](https://www.elsau.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (every Friday, on holidays the next working day) and the dates of the organic waste collection (Wednesday, no regular pattern) are in the config file [`elsau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/elsau.yml), based on the [Abfallkalender 2027](https://www.elsau.ch/_docn/7358281/Abfallkalender_2027.pdf).
The replacement dates for waste in the table are generated by the rule and therefore ignored by the script.

### Schwerzenbach

Schwerzenbach publishes [ICS files per year](https://www.schwerzenbach.ch/dienstleistungen/umwelt-und-bauen/recycling-und-entsorgung/digitaler-abfallkalender-1/) (one for all collections and one per waste type).
The script [`schwerzenbach.py`](https://github.com/metaodi/openerz/blob/main/csv/schwerzenbach/schwerzenbach.py) reads the links to the files for all collections («für digitalen Kalender») from this page.

### Lufingen

Lufingen lists the collections of organic waste, paper, cardboard, metal, incombustibles (Grubengut) and special waste in a [table on the municipality website](https://www.lufingen.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods (every Monday) are generated from rules in the config file [`lufingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/lufingen.yml), based on the [regular collection](https://www.lufingen.ch/_rte/regelmaessigeranlass/519) on the municipality website.
The replacement dates for holidays 2027 follow the pattern of the table and must be checked when the Abfallkalender 2027 is published.

### Oberembrach

Oberembrach lists the collections of organic waste, paper and cardboard, the chipping service and special waste in a [table on the municipality website](https://www.oberembrach.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Waste and bulky goods are generated from rules in the config file [`oberembrach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberembrach.yml), based on the [Abfallkalender 2027](https://www.oberembrach.ch/online-schalter/160201/download):
every Monday in the village (area `Dorf`), on Monday of odd calendar weeks in the hamlets and farms (area `Weiler`).

### Opfikon

Opfikon lists the collections of paper, cardboard, the chipping service and special waste in a [table on the municipality website](https://www.opfikon.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
Cardboard is collected additionally in Glattpark, so the cardboard dates are split into the areas `glattpark` and `stadt` (rest of the city).
Waste and bulky goods (every Thursday) and organic waste (every Wednesday) are generated from rules in the config file [`opfikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/opfikon.yml), based on the [Entsorgungskalender 2027](https://www.opfikon.ch/_doc/7380352).

### Pfäffikon ZH

The collection dates of Pfäffikon ZH (not to be confused with the village Pfäffikon SZ, which belongs to Freienbach) are published by the Gemeindewerke Pfäffikon (GWP) as [public Google calendars](https://www.gwpzh.ch/kalender), one per waste type or area (Sammelkreis).
The script [`pfaeffikon.py`](https://github.com/metaodi/openerz/blob/main/csv/pfaeffikon/pfaeffikon.py) reads the calendar IDs from this page and downloads the ICS files
(`https://calendar.google.com/calendar/ical/<id>%40group.calendar.google.com/public/basic.ics`).
Waste and bulky goods (area `1` and areas `2`+`3`) and organic waste (areas `1`, `2` and `3`) differ per area, the area is taken from the calendar name.
All other collections are the same in the whole municipality. Organic waste is not collected on public holidays.
The stations are listed on the [GWP website](https://www.gwpzh.ch/abfall/wertstoffsammelstellen).

### Feuerthalen

Feuerthalen publishes a yearly Abfallkalender as PDF ([2026](https://www.feuerthalen.ch/public/upload/assets/1864/Abfallkalender%202026.pdf), [2027](https://www.feuerthalen.ch/public/upload/assets/1953/Abfallkalender%202027.pdf)) in the [online counter](https://www.feuerthalen.ch/verwaltung/online-schalter.html/384/l/de/product/7).
The data is transferred manually into rules in the config file [`feuerthalen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/feuerthalen.yml).
Unlike the other municipalities of the district of Andelfingen, Feuerthalen is not a member of the Kehrichtorganisation Wyland (KEWY).

### Dachsen

Dachsen publishes a yearly Entsorgungskalender as PDF ([2026](https://www.dachsen.ch/_doc/6512387), [2027](https://www.dachsen.ch/_doc/7386691)) on the [municipality website](https://www.dachsen.ch/abfall), including a leaflet with all dates of the organic waste collection.
The data is transferred manually into rules in the config file [`dachsen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dachsen.yml).
Waste and bulky goods are collected by the [Kehrichtorganisation Wyland (KEWY)](https://kewy.ch/kehricht/), which also publishes the replacement dates for public holidays.

### Buch am Irchel

Buch am Irchel publishes a yearly [Abfallkalender as PDF](https://www.buchamirchel.ch/_doc/1044511) and the dates of the paper, chipping service and special waste collections in the [rule texts on the municipality website](https://www.buchamirchel.ch/abfalldaten) (i-web).
The data is transferred manually into rules in the config file [`buch-am-irchel.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buch-am-irchel.yml).
Waste and bulky goods are collected by the [Kehrichtorganisation Wyland (KEWY)](https://kewy.ch/kehricht/).

### Henggart

Henggart lists the collections of organic waste, paper and cardboard, the chipping service and special waste in a [table on the municipality website](https://www.henggart.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache. Place and time of the special waste collection are read from the detail page of the event.
The script to generate the CSV is `henggart.py`. Waste and bulky goods (every Wednesday, collected by the [KEWY](https://kewy.ch/kehricht/)) are generated from rules in the config file [`henggart.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/henggart.yml).

### Stallikon

Stallikon publishes a yearly [Abfallkalender as PDF](https://www.stallikon.ch/public/upload/assets/6700/Stallikon_Abfallkalender_2027.pdf) with the collection dates per month as text.
The data is transferred manually into rules in the config file [`stallikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/stallikon.yml).
The waste management of the district of Affoltern is organised by the [Dienstleistungscenter Amt (DILECA)](https://www.dileca.ch/abfall.php).

### Wettswil am Albis

Wettswil am Albis publishes a yearly [Abfall-Kalender as PDF](https://www.wettswil.ch/public/upload/assets/10070/Abfallkalender%202027.pdf) (same layout as the calendars of the [DILECA](https://www.dileca.ch/abfall.php)).
The data is transferred manually into rules in the config file [`wettswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wettswil.yml).

### Bonstetten

Bonstetten lists organic waste, paper, cardboard, Christmas trees and special waste in a [table on the municipality website](https://www.bonstetten.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The script to generate the CSV is `bonstetten.py`. The waste collection is generated from a rule in the config file [`bonstetten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bonstetten.yml), based on the [Abfall-Kalender 2027](https://www.bonstetten.ch/_doc/7411492).
Collection stations are taken from the [list on the municipality website](https://www.bonstetten.ch/abfallorte).

### Brugg

Brugg publishes a yearly [Entsorgungskalender as PDF](https://www.brugg.ch/public/upload/assets/13848/20261209_Entsortungskalender_2027_WEB.pdf) (table with the dates per month).
The rule config [`brugg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/brugg.yml) splits the city into five areas, because the areas for waste and garden waste (Aare links, Aare rechts, Villnachern) differ from those for paper and cardboard. All dates were checked against the table.
The website resets automated connections from the cloud environment, the PDF has to be downloaded manually. The collection stations come from the PDF.

### Würenlos

Würenlos publishes a yearly [Entsorgungskalender as PDF](https://www.wuerenlos.ch/fileadmin/00_website/entsorgungskalender/entsorgungskalender_2027.pdf) (symbols in a grid per month).
The data is transferred manually into rules in the config file [`wuerenlos.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wuerenlos.yml).
The website answers automated requests from the cloud environment with 403, the PDF has to be downloaded manually. The collection stations come from the map in the PDF.

### Kaiseraugst, Wallbach and Zeiningen (GAF)

The rule configs are based on the GAF Entsorgungs- und Recyclingkalender 2027 as PDF, all with the same layout (route plan with a column per month): [Kaiseraugst](https://www.kaiseraugst.ch/_docn/7441231/Kaiseraugst_Kalender_2027.pdf) with a [separate calendar for the Liebrüti quarter](https://www.kaiseraugst.ch/_docn/7441234/Liebr%C3%BCti_Kalender_2027.pdf) (own area), [Wallbach](https://www.wallbach.ch/_doc/7395649) and [Zeiningen](https://www.zeiningen.ch/_doc/7440961).
In Liebrüti the household waste goes into press containers, bulky goods are only collected after registration. The collection stations come from the calendars and the municipality websites.

### Further municipalities in Aargau

These rule configs are transferred manually from the yearly PDF calendars, the collection stations come from the calendars or the municipality websites:

- Aarburg: [Abfallkalender 2027](https://www.aarburg.ch/_docn/7355998/Abfallkalender_2027_-_pdf.pdf), [`aarburg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/aarburg.yml)
- Bremgarten AG: [Recycling- und Terminkalender 2027](https://www.bremgarten.ch/_rtr/publikation_44252), [`bremgarten-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bremgarten-ag.yml) (waste zones I and II, Hermetschwil-Staffeln). The zones are only shown on a map in the PDF.
- Fislisbach: [Abfuhrkalender 2027](https://www.fislisbach.ch/fileadmin/00_website/Online-Schalter/Bau_und_Planung/Abfuhrkalender_2027.pdf), [`fislisbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/fislisbach.yml). The text layer contains remains of older calendars, only the rendered page counts.
- Neuenhof: [Entsorgungskalender 2027](https://www.neuenhof.ch/fileadmin/user_upload/Entsorgungskalender_2027.pdf), [`neuenhof.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/neuenhof.yml)
- Obersiggenthal: [Entsorgungskalender 2027](https://www.obersiggenthal.ch/fileadmin/user_upload/Entsorgungskalender_2027_Homepage.pdf), [`obersiggenthal.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/obersiggenthal.yml)
- Oftringen: Abfallkalender 2027 linked on the [municipality website](https://www.oftringen.ch/entsorgung), [`oftringen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oftringen.yml) (Nord and Süd). The `robots.txt` disallows the directory of the PDF, it has to be downloaded manually.
- Buchs AG: leaflet «Abfall-Entsorgung 2027» (graphical year grid, linked on the [website](https://www.buchs-aargau.ch/verwaltung/abteilungen-bereiche/bauamt-werkhof-friedhof.html/104); `robots.txt` disallows Claude, download the PDF manually), [`buchs-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buchs-ag.yml) (Dorfteil West and Ost for paper and cardboard), stations from the same PDF
- Deitingen (SO): Entsorgungsinformationen 2027 (PDF, linked on the [website](https://www.deitingen.ch/verwaltung/abfall-entsorgung), download it manually), [`deitingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/deitingen.yml), station from the same PDF. The special waste collection is left out, the list (08.04.) and the grid (08.05.) contradict each other.
- Erlinsbach AG and Erlinsbach SO: common Entsorgungskalender 2027 (PDF, linked on the [website of Erlinsbach SO](https://www.erlinsbach-so.ch/umwelt-entsorgung/abfallkalender.html/228); `robots.txt` disallows Claude, download the PDF manually), [`erlinsbach-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/erlinsbach-ag.yml) and [`erlinsbach-so.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/erlinsbach-so.yml). Only the dates of paper and cardboard differ. The collection station Kalkhof is used by both municipalities and listed in Erlinsbach AG.
- Mellingen: Abfallkalender and Abfuhrplan 2027 (PDFs in the Online-Schalter, linked on the [website](https://www.mellingen.ch/werke/abfall.html/300); `robots.txt` disallows Claude, download the PDFs manually), [`mellingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/mellingen.yml), stations from the same PDF. Oil and scrap metal are only taken in Birr.
- Windisch: Abfallkalender 2027 (PDF and one iCalendar file per waste type) on the [website](https://www.windisch.ch/bauen-umwelt/umwelt/entsorgung.html/119) (the server drops connections, download the files manually), [`windisch.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/windisch.yml), checked against the iCalendar files, stations from [recycling-map.ch](https://recycling-map.ch/)
- Suhr: [Entsorgungskalender 2027](https://www.suhr.ch/_docn/7441003/Entsorgungskalender_2027.pdf), [`suhr.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/suhr.yml) (Dorf and Aarauerfeld). Organic waste is partly collected on Thursday in Aarauerfeld, the calendar does not name the streets, so only Wednesday is included.
- Villmergen: [table and rules on the municipality website](https://www.villmergen.ch/abfalldaten) (i-web), [`villmergen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/villmergen.yml). The replacement dates for holidays on Monday are published later and still missing.
- Würenlingen: [Entsorgungsplan 2027](https://www.wuerenlingen.ch/fileadmin/wue_entsorgungsplan_27_WEB.pdf), [`wuerenlingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wuerenlingen.yml)
- Zurzach: [Entsorgungskalender 2027](https://www.zurzach.ch/abfallkalender), [`zurzach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zurzach.yml) (same dates for all localities)
- Reinach AG: [Abfallkalender 2027](https://www.reinach.ch/public/upload/assets/6574/Abfallkalender%202027.pdf?fp=1797427435233) (year grid with colors; `robots.txt` disallows Claude, download the PDF manually), [`reinach-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/reinach-ag.yml), station from the same PDF
- Möriken-Wildegg: [Entsorgungsplan 2027](https://www.moeriken-wildegg.ch/public/upload/assets/6543/Moeriken-Wildegg-Entsorgungsplan-2027.pdf?fp=1794557128969) (`robots.txt` disallows Claude, download the PDF manually), [`moeriken-wildegg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/moeriken-wildegg.yml), stations from the same PDF
- Menziken: [Entsorgungskalender 2027](https://www.menziken.ch/public/upload/assets/21618/Entsorgungskalender%202027.pdf?fp=2) (year grid with colors and lists of dates; the server often drops connections, the PDF may have to be downloaded manually), [`menziken.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/menziken.yml), stations from the same PDF
- Gebenstorf: [Entsorgungsplan 2027](https://www.gebenstorf.ch/wAssets/docs/dorf-wirtschaft/entsorgung/abfallkalender/Abfallkalender-2027.pdf) (the server drops connections from the cloud, download the PDF manually), [`gebenstorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gebenstorf.yml), stations from the same PDF
- Kölliken: [Entsorgungskalender 2027](https://www.koelliken.ch/wAssets/docs/Politik_Verwaltung/Verwaltung/Abteilungen/Bau/Entsorgungskalender-2027.pdf) (the server drops connections from the cloud, download the PDF manually), [`koelliken.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/koelliken.yml), stations from the same PDF
- Strengelbach: [Entsorgungsplan 2027](https://www.strengelbach.ch/de/verwaltung/dokumente/dokumente/Entsorgungsplan-Strengelbach-2027.pdf) (the server drops connections from the cloud, download the PDF manually), [`strengelbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/strengelbach.yml), stations from the same PDF
- Niederrohrdorf: [Abfallkalender 2027](https://www.niederrohrdorf.ch/wAssets/docs/Abfallkalender-2027.pdf) (year grid with abbreviations; the server drops connections from the cloud, download the PDF manually), [`niederrohrdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niederrohrdorf.yml), stations from the same PDF
- Unterentfelden: [Entsorgungsplan 2027](https://www.unterentfelden.ch/public/upload/assets/4988/Entsorgungskalender%202027.pdf?fp=1) (headings only as graphics; the server drops connections from the cloud, download the PDF manually), [`unterentfelden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/unterentfelden.yml), stations from the same PDF
- Sins: [Recyclingkalender 2027](https://www.sins.ch/public/upload/assets/8480/Recyclingkalender%202027.pdf?fp=1) (only rules, no dates; the server drops connections from the cloud, download the PDF manually), [`sins.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/sins.yml), stations from the same PDF
- Oberrohrdorf: [Entsorgungskalender 2027](https://www.oberrohrdorf.ch/fileadmin/00_website/Online-Schalter/datasheet/Abfallentsorgung/Abfallkalender_2027_-_Vorlage_mit_Kunststoffterminen.pdf) (table with dates; the server rejects requests from the cloud, download the PDF manually), [`oberrohrdorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberrohrdorf.yml), stations from the same PDF
- Ennetbaden: [Entsorgungskalender 2027](https://www.ennetbaden.ch/fileadmin/gemeinde-ennetbaden/00_website/07_Verwaltung/Abfallkalender2027.pdf) (rules and dates; the server rejects requests from the cloud, download the PDF manually), [`ennetbaden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/ennetbaden.yml), stations from the same PDF
- Meisterschwanden: [Entsorgungskalender 2027](https://www.meisterschwanden.ch/public/upload/assets/7167/Entsorgungskalender%202027.pdf) (table with dates; the server drops connections from the cloud, download the PDF manually), [`meisterschwanden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/meisterschwanden.yml), stations from the same PDF
- Waltenschwil: [Abfuhrdaten 2027](https://www.waltenschwil.ch/public/upload/assets/630/Abfuhrdaten%202027.pdf?fp=1) (lists of dates; the server drops connections from the cloud, download the PDF manually), [`waltenschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/waltenschwil.yml), stations from [recycling-map.ch](https://recycling-map.ch/)
- Killwangen: [Entsorgungskalender 2027](https://www.killwangen.ch/fileadmin/00_website/02_Leben___Wohnen/Entsorgung/Entsorgungskalender_2027.pdf) (rules and dates, green waste only until November; the server rejects requests from the cloud, download the PDF manually), [`killwangen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/killwangen.yml), stations from the same PDF
- Birr: [Abfuhr und Entsorgung 2027](https://www.birr.ch/public/upload/assets/4945/Abfuhr%20und%20Entsorgung%202027.pdf?fp=2) (scan) and [Abfuhrdaten 2027](https://www.birr.ch/public/upload/assets/4802/Abfuhrdaten%202027.pdf?fp=2) (list of waste dates); robots.txt blocks AI crawlers, download the PDFs manually, [`birr.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/birr.yml), stations from the same PDF
- Staufen: [Entsorgungsplan 2027](https://www.staufen.ch/public/upload/assets/4880/Entsorgungskalender_2027.pdf?fp=1) (rules and dates, green waste only in containers at five places); robots.txt blocks AI crawlers, download the PDF manually, [`staufen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/staufen.yml), stations from the same PDF
- Widen: [Entsorgungsplan 2027](https://www.widen.ch/public/upload/assets/3972/Entsorgungsplan%202027.pdf) (dates only as colours in a year grid); robots.txt blocks AI crawlers, download the PDF manually, [`widen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/widen.yml), stations from the same PDF
- Bergdietikon: [Abfallkalender 2027](https://www.bergdietikon.ch/public/upload/assets/816/Abfallkalender%202027.pdf?fp=3) (year grid, paper with own dates for Langenmoos and Schönenberg); robots.txt blocks AI crawlers, download the PDF manually, [`bergdietikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bergdietikon.yml), stations from the same PDF
- Murgenthal: rules from the 2027 waste calendar PDF, downloaded by hand, [`murgenthal.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/murgenthal.yml), stations from the same PDF
- Seengen: rules from the 2027 waste calendar PDF, downloaded by hand, [`seengen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/seengen.yml), stations from the same PDF
- Hunzenschwil: rules from the 2027 waste calendar PDF, downloaded by hand, [`hunzenschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hunzenschwil.yml), stations from the same PDF
- Muhen: rules from the 2027 waste calendar PDF, downloaded by hand, [`muhen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/muhen.yml), stations from the same PDF
- Merenschwand: rules from the 2027 waste calendar PDF, downloaded by hand, [`merenschwand.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/merenschwand.yml), stations from the same PDF
- Unterkulm: rules from the 2027 collection dates PDF, downloaded by hand, [`unterkulm.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/unterkulm.yml), stations from the 2025 disposal leaflet
- Oberkulm: rules from the 2027 waste calendar PDF, downloaded by hand, [`oberkulm.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberkulm.yml), stations from the same PDF
- Gontenschwil: rules from the 2027 waste calendar PDF, downloaded by hand, [`gontenschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gontenschwil.yml), stations from the same PDF
- Oberlunkhofen: rules from the 2027 waste calendar PDF, downloaded by hand, [`oberlunkhofen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberlunkhofen.yml), stations from the same PDF
- Beinwil am See: rules from the 2027 waste calendar PDF, downloaded by hand, [`beinwil-am-see.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/beinwil-am-see.yml), stations from the 2026 disposal leaflet
- Birmenstorf: rules from the 2027 waste calendar PDF, [`birmenstorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/birmenstorf.yml), stations from the same PDF
- Ehrendingen: rules from the 2027 waste calendar PDF, [`ehrendingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/ehrendingen.yml), stations from the same PDF
- Jonen: rules from the 2027 waste calendar PDF, [`jonen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/jonen.yml), stations from the same PDF
- Remetschwil: rules from the 2027 waste calendar PDF, [`remetschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/remetschwil.yml), stations from the same PDF
- Stetten: rules from the 2027 waste calendar PDF, [`stetten-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/stetten-ag.yml), stations from the same PDF and the [municipal website](https://stetten-ag.ch)
- Vordemwald: rules from the 2027 waste calendar PDF, [`vordemwald.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/vordemwald.yml), stations from the same PDF
- Zufikon: rules from the 2027 waste calendar PDF and the municipal date list, [`zufikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zufikon.yml), stations from the [municipal website](https://zufikon.ch/entsorgungsplan)
- Laufenburg: rules from the 2027 waste calendar PDF, downloaded by hand, [`laufenburg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/laufenburg.yml), stations from the [municipal website](https://www.laufenburg.ch/abfallorte)
- Koblenz: rules from the 2027 waste calendar PDF, downloaded by hand, [`koblenz.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/koblenz.yml), stations from the same PDF and the municipal website
- Biberstein: rules from the 2027 waste calendar PDF, downloaded by hand, [`biberstein.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/biberstein.yml), stations from the same PDF
- Künten: rules from the 2027 waste calendar PDF, downloaded by hand, [`kuenten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/kuenten.yml), stations from the same PDF
- Arni (AG): rules from the 2027 waste calendar PDF, downloaded by hand, [`arni-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/arni-ag.yml), stations from the same PDF
- Boniswil: rules from the 2027 waste calendar PDF, downloaded by hand, [`boniswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/boniswil.yml), stations from the same PDF
- Hirschthal: rules from the 2027 waste calendar PDF, downloaded by hand, [`hirschthal.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hirschthal.yml), stations from the same PDF
- Auenstein: rules from the 2027 waste calendar PDF, downloaded by hand, [`auenstein.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/auenstein.yml), stations from the same PDF
- Unterlunkhofen: rules from the 2027 waste calendar PDF, downloaded by hand, [`unterlunkhofen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/unterlunkhofen.yml), stations from the same PDF
- Egliswil: rules from the 2027 waste calendar PDF, downloaded by hand, [`egliswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/egliswil.yml), stations from the same PDF
- Bellikon: rules from the 2027 iCalendar files, downloaded by hand, [`bellikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bellikon.yml), stations from the municipal website
- Veltheim (AG): rules from the 2027 waste calendar PDF, [`veltheim.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/veltheim.yml), stations from the leaflet of the municipality
- Mumpf: rules from the 2027 waste calendar PDF, [`mumpf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/mumpf.yml), stations from the same PDF
- Holderbank (AG): rules from the 2027 waste calendar PDF, [`holderbank-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/holderbank-ag.yml), stations from the same PDF
- Fischbach-Göslikon: rules from the 2027 waste calendar PDF, [`fischbach-goeslikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/fischbach-goeslikon.yml), stations from the same PDF
- Wohlenschwil: rules from the 2027 waste calendar PDF, [`wohlenschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wohlenschwil.yml), stations from the same PDF
- Birrwil: rules from the 2027 waste calendar PDF, downloaded by hand, [`birrwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/birrwil.yml), stations from the same PDF
- Schmiedrued: dates from the 2027 waste calendar PDF, downloaded by hand, [`schmiedrued.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schmiedrued.yml), stations from the same PDF
- Dürrenäsch: rules from the 2027 waste calendar PDF, downloaded by hand, [`duerrenaesch.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/duerrenaesch.yml), stations from the same PDF
- Wittnau: rules from the 2027 waste calendar PDF, downloaded by hand; replacement dates on public holidays are not published yet, [`wittnau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wittnau.yml), stations from the same PDF
- Zetzwil: rules from the 2027 waste calendar PDF, downloaded by hand, [`zetzwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zetzwil.yml), stations from the same PDF
- Mülligen: rules from the 2027 waste calendar PDF, downloaded by hand, [`muelligen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/muelligen.yml), stations from the same PDF
- Oeschgen: weekday rule from the undated waste plan PDF (as of April 2026), no replacement dates for public holidays, [`oeschgen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oeschgen.yml), stations from the same PDF
- Staffelbach: rules from the 2027 waste calendar PDF, times and stations from the legend of the 2026 calendar, [`staffelbach.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/staffelbach.yml)
- Tegerfelden: rules from the PDFs "Entsorgungsdaten 2027" and "Abfuhrdaten Grüngut 2027", [`tegerfelden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/tegerfelden.yml), stations from the same PDF
- Uerkheim: rules from the 2027 waste calendar PDF, Christmas trees from a notice on the website, [`uerkheim.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/uerkheim.yml), stations from the same PDF
- Tägerig: rules from the 2027 waste calendar PDF, [`taegerig.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/taegerig.yml), stations from the website
- Schneisingen: rules from the i-web table and rule texts on the website, [`schneisingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schneisingen.yml), stations from the website
- Beinwil (Freiamt): rules per route from the 2027 waste calendar PDF (scan), [`beinwil-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/beinwil-ag.yml), stations from the same PDF
- Bünzen: rules from the 2027 waste calendar PDF, small bulky goods from the waste regulations, [`buenzen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buenzen.yml), stations from the same PDF
- Buttwil: rules from the 2027 waste calendar PDF (scan), [`buttwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buttwil.yml), stations from the website
- Büttikon: rules from the 2027 waste calendar PDF, paper only until summer 2027, [`buettikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buettikon.yml), stations from the same PDF
- Buchberg: rules from the 2027 waste plan PDF (`buchberg.ch/public/upload/assets/1071/Entsorgungsplan_2027.pdf`; `robots.txt` blocks ClaudeBot, download it manually), [`buchberg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/buchberg.yml), stations from the same PDF
- Gächlingen: rules from the 2027 village calendar PDF and the corrections of the municipality (gaechlingen.ch), [`gaechlingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gaechlingen.yml), stations from the 2027 waste leaflet
- Hallau: rules from the 2027 waste calendar PDF, [`hallau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hallau.yml), stations from the same PDF; hazardous waste date from the leaflet of the Interkantonales Labor
- Oberhallau: rules from the 2027 waste calendar and leaflet PDF, [`oberhallau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberhallau.yml), stations from the same PDF; green waste and cardboard are drop-off dates
- Thayngen: rules from the 2027 waste calendar PDFs (Thayngen/Barzheim, Unterer Reiat), checked against the ICS files in `thayngen.ch/fileadmin/kalender/`, [`thayngen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/thayngen.yml), stations from the website
- Wilchingen: rules from the graphical 2027 calendar PDF (areas Wilchingen and Osterfingen), [`wilchingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wilchingen.yml), stations from the waste leaflet; hazardous waste date from the leaflet of the Interkantonales Labor
- Gansingen: rules from the 2027 waste plan PDF, [`gansingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gansingen.yml), stations from the same PDF
- Münchwilen (AG): waste and bulky goods weekly on Thursday (replacement dates for 6 and 27 May not yet published), paper and cardboard on six Mondays, [`muenchwilen-ag.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/muenchwilen-ag.yml), stations from the same PDF
- Bottenwil: waste on Friday in odd weeks (weekly from June to August), organic on Thursday in odd weeks, paper and cardboard on four Wednesdays, [`bottenwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bottenwil.yml), stations from the same PDF
- Geltwil: waste, bulky goods and organic as dates from the colour grid, [`geltwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/geltwil.yml), no collection station in the municipality
- Obermumpf: waste and bulky goods weekly on Thursday (next working day after public holidays), rule from the website; paper dates for 2027 not yet published, [`obermumpf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/obermumpf.yml), stations from the same page
- Eggenwil: waste and bulky goods weekly on Monday (next working day after public holidays), organic on Tuesday, paper and cardboard five times, chipping service, [`eggenwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/eggenwil.yml), stations from the same PDF
- Leutwil: waste and bulky goods weekly on Thursday (Friday 7 May instead of Ascension Day), organic every other Thursday, chipping service, [`leutwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/leutwil.yml), stations from the same PDF
- Bettwil: waste and bulky goods every other Wednesday, organic on Tuesday, paper and cardboard on seven Mondays, drop-off dates for metal, electronics and mineral waste, [`bettwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bettwil.yml), stations from the same PDF
- Wiliberg: waste every other Saturday (Monday 27 December instead of Christmas), paper in April and October, scrap metal in April, [`wiliberg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wiliberg.yml), stations from the same PDF
- Wegenstetten: waste and bulky goods weekly on Friday, organic on Wednesday, plastic every other Thursday, paper and cardboard four times (GAF calendar), [`wegenstetten.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wegenstetten.yml), stations from the same PDF
- Schlossrued: waste and bulky goods, separate route for the outlying farms, chipping service, one date each for scrap metal, mineral and special waste, [`schlossrued.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schlossrued.yml), stations from the calendar and the municipality website
- Uezwil: waste and bulky goods every other Wednesday, organic every other Tuesday (monthly in winter), [`uezwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/uezwil.yml), stations from the calendar and the municipality website
- Ammerswil: waste and bulky goods weekly on Wednesday, organic on Friday, [`ammerswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/ammerswil.yml), stations from the calendar and the municipality website
- Rottenschwil: waste and bulky goods on Friday, [`rottenschwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/rottenschwil.yml), stations from the calendar and the municipality website
- Hallwil: waste weekly on Tuesday, organic every other Friday from March to December, [`hallwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hallwil.yml), stations from the calendar and the municipality website
- Islisberg: waste and bulky goods weekly on Monday, no organic collection, paper dates provisional, [`islisberg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/islisberg.yml), stations from the calendar and the municipality website
- Kallern: waste and bulky goods every other Wednesday, [`kallern.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/kallern.yml), stations from the calendar and the municipality website
- Olsberg: waste weekly on Monday, organic on Friday, bulky goods four times (GAF calendar), [`olsberg.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/olsberg.yml), stations from the calendar and the municipality website
- Hellikon: waste and bulky goods weekly on Friday, organic on Wednesday (GAF calendar), [`hellikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hellikon.yml), stations from the calendar and the municipality website
- Mönthal: waste and bulky goods weekly on Wednesday, organic dates only published in the bulletin (so far 8 January), [`moenthal.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/moenthal.yml), stations from the calendar and the municipality website
- Rupperswil: Sammelkalender 2027 (PDF and iCalendar, downloaded manually, not found on the [website](https://www.rupperswil.ch/abfalldaten)), [`rupperswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/rupperswil.yml); checked against the iCalendar file
- Hägglingen: Entsorgungsplan 2027 (PDF, downloaded manually, not found on the [website](https://www.haegglingen.ch/entsorgung)), [`haegglingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/haegglingen.yml)
- Niederlenz: [Informationsblatt 2027](https://www.niederlenz.ch/domains/niederlenz_tpl_128/data/free_docs/Abfallkalender%202027.pdf) and the leaflet for organic waste on the [website](https://www.niederlenz.ch/de/Themen/Abfallentsorgung), [`niederlenz.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niederlenz.yml)
- Mägenwil: [Entsorgungskalender](https://www.maegenwil.ch/fileadmin/00_website/Bilder_Dateien/08_Umwelt_Verkehr/00_Abfallentsorgung/Entsorgungskalender.pdf) (dates) and [Abfallkalender](https://www.maegenwil.ch/fileadmin/00_website/Bilder_Dateien/08_Umwelt_Verkehr/00_Abfallentsorgung/Abfallkalender.pdf) 2027, [`maegenwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/maegenwil.yml); the text layer lacks single entries (10.08.), check the rendered page
- Gipf-Oberfrick: [Entsorgungs-Kalender 2027](https://www.gipf-oberfrick.ch/_doc/7441657), [`gipf-oberfrick.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/gipf-oberfrick.yml); the replacement dates for holidays on Thursday (06.05. and 27.05.) are published later and still missing
- Berikon: [Entsorgungsplan 2027](https://www.berikon.ch/online-schalter/163168/download), [`berikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/berikon.yml); scanned PDF, the text layer contains errors, only the rendered page counts
- Sarmenstorf: [Entsorgungskalender 2027](https://www.sarmenstorf.ch/online-schalter/163000/download) and the [table on the website](https://www.sarmenstorf.ch/abfalldaten) (i-web), [`sarmenstorf.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/sarmenstorf.yml)
- Fahrwangen: [Entsorgungsplan 2027](https://www.fahrwangen.ch/online-schalter/58601/download), [`fahrwangen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/fahrwangen.yml)
- Dintikon: [Entsorgungskalender 2027](https://www.dintikon.ch/files/get-file/1275), [`dintikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/dintikon.yml)
- Oberentfelden: [Entsorgungs-Kalender 2027](https://www.oberentfelden.ch/_doc/7421944), [`oberentfelden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberentfelden.yml); year grid with symbols, Dorfteil West and Ost as areas
- Safenwil: [Entsorgungsplan 2027](https://www.safenwil.ch/_docn/7323085/Entsorgungsplan_2027.pdf), [`safenwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/safenwil.yml); the chipping service only has the first day of the week
- Schafisheim: [Recycling-Kalender 2027](https://www.schafisheim.ch/online-schalter/147797/download), [`schafisheim.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/schafisheim.yml)
- Othmarsingen: [Abfuhr und Entsorgung 2027](https://www.othmarsingen.ch/online-schalter/163012/download), [`othmarsingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/othmarsingen.yml)
- Klingnau: [Abfallentsorgung 2027](https://www.klingnau.ch/files/Abfallkalender_2027.pdf), [`klingnau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/klingnau.yml)
- Endingen: [Entsorgungsdaten 2027](https://www.endingen.ch/_doc/7442104) and the [table on the website](https://www.endingen.ch/abfallsammlung) (i-web), [`endingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/endingen.yml); Endingen and Unterendingen as areas for paper and cardboard
- Leuggern: [table on the website](https://www.leuggern.ch/abfallsammlung) (i-web), [`leuggern.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/leuggern.yml); paper, cardboard and the chipping service are not published yet for 2027
- Villigen: [Entsorgungsplan 2027](https://www.villigen.ch/media/abfallkalender_2027.pdf) and [Kehrichtabfuhr 2027](https://www.villigen.ch/media/kehrichtabfuhr_2027.pdf), [`villigen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/villigen.yml)

The servers of Fislisbach, Neuenhof, Obersiggenthal and Würenlingen answer some automated requests with 403, the PDFs may have to be downloaded manually.

### Affoltern am Albis

Affoltern am Albis publishes a yearly [Entsorgungskalender as PDF](https://www.stadtaffoltern.ch/_doc/7357378) (year grid, east and west of the railway line as areas `ost` and `west`).
The data is transferred manually into rules in the config file [`affoltern-am-albis.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/affoltern-am-albis.yml) and was checked against every day of the grid.
The collection station comes from the [list on the municipality website](https://www.stadtaffoltern.ch/abfallorte), the stops of the Öki-Mobil are not included.

### Bauma, Dättlikon, Eglisau, Kappel am Albis, Niederglatt, Oberweningen, Russikon, Seegräben, Steinmaur and Uitikon

These municipalities in the canton of Zurich publish a yearly waste calendar as PDF. The data is transferred manually into rules in the config files. The document ids change every year, start from the page of the municipality.

- **Bauma** ([`bauma.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/bauma.yml)): [Recyclingkalender](https://www.bauma.ch/_docn/7438354/Recycling_Kalender_Bauma_2027-2.pdf), linked on the [waste page](https://www.bauma.ch/_rte/regelmaessigeranlass/1913), symbols in a year grid
- **Dättlikon** ([`daettlikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/daettlikon.yml)): [Entsorgungsmerkblatt](https://www.daettlikon.ch/_doc/7402573), checked against the [ICS](https://www.daettlikon.ch/_doc/7402576) of the same [publication](https://www.daettlikon.ch/_rte/publikation/654667)
- **Eglisau** ([`eglisau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/eglisau.yml)): [Entsorgungskalender](https://www.eglisau.ch/fileadmin/user_upload/Diverse/Entsorgung/Entsorgungskalender_27.pdf)
- **Kappel am Albis** ([`kappel-am-albis.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/kappel-am-albis.yml)): [Abfallkalender](https://www.kappel-am-albis.ch/online-schalter/116503/download)
- **Niederglatt** ([`niederglatt.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/niederglatt.yml)): [Abfallkalender](https://www.niederglatt-zh.ch/_doc/7445650)
- **Oberweningen** ([`oberweningen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/oberweningen.yml)): [Abfallkalender](https://www.oberweningen.ch/_doc/7377337), shared with Schöfflisdorf
- **Russikon** ([`russikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/russikon.yml)): [Entsorgungsplan](https://www.russikon.ch/online-schalter/89206/download), symbols per day
- **Seegräben** ([`seegraeben.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/seegraeben.yml)): [Entsorgungskalender](https://www.seegraeben.ch/online-schalter/161698/download), symbols in a year grid
- **Steinmaur** ([`steinmaur.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/steinmaur.yml)): [Abfallkalender](https://www.steinmaur.ch/online-schalter/160507/download)
- **Uitikon** ([`uitikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/uitikon.yml)): [Entsorgungsunterlagen](https://www.uitikon.ch/_doc/7411600)

The stations come from the calendars and the pages `/abfallorte` of the municipalities.

### Greifensee and Hittnau

[Greifensee](https://www.greifensee.ch/abfalldaten) and [Hittnau](https://www.hittnau.ch/abfalldaten) list the single dates in a table on the website (i-web, parsed with `openerzpy.parse_iweb` in `csv/<region>/<region>.py`).
The weekly collections are rules in the config files [`greifensee.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/greifensee.yml) and [`hittnau.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hittnau.yml), based on the texts on the websites.
The calendars 2027 are not published yet, so **the replacement dates for holidays are missing** (Greifensee: Good Friday; Hittnau: Easter Monday and Whit Monday).
The organic waste dates of Greifensee in winter are derived from the rule "every second Friday", those in December are provisional.
The stations come from the pages `/abfallorte`.

### Obfelden

Obfelden publishes a yearly Abfallkalender as PDF on the [website](https://www.obfelden.ch/) (the server answers with 403 in the cloud, download the PDF manually).
The rules are in the config file [`obfelden.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/obfelden.yml), the stations come from the same PDF.

### Rifferswil

Rifferswil publishes a yearly [Entsorgungskalender as PDF](https://www.rifferswil.ch/_docn/7377244/Entsorgungskalender_2027_WEB.pdf) (scanned, the dates are only shown as symbols in a year grid).
The data is transferred manually into rules in the config file [`rifferswil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/rifferswil.yml).
Places and times of the collection points are taken from the [waste page of the municipality](https://www.rifferswil.ch/abfallentsorgung).

### Wald ZH

Wald ZH lists the collections of paper, cardboard, Christmas trees, the chipping service and special waste in a [table on the municipality website](https://www.wald-zh.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache. Place and time of the special waste collection are read from the detail page of the event.
The script to generate the CSV is `wald-zh.py`. Waste, bulky goods and organic waste are collected per Kreis (areas `1` and `2`) and generated from rules in the config file [`wald-zh.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wald-zh.yml), based on the [Recyclingkalender 2027](https://www.wald-zh.ch/_doc/7367023).

### Hinwil

Hinwil lists the collections of organic waste and cardboard (per Kreis), paper and Christmas trees in a [table on the municipality website](https://www.hinwil.ch/abfalldaten) (i-web, parsed with `openerzpy.parse_iweb`).
The table only contains collections from today on, older entries are kept from the cache.
The script to generate the CSV is `hinwil.py`. Waste, bulky goods and the chipping service are generated from rules in the config file [`hinwil.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/hinwil.yml), based on the [Abfallplan 2027](https://www.hinwil.ch/_doc/7389289).
Each waste type uses its own division of the municipality; the areas `dorf`, `berg`, `aussenrum` and `industrie` follow the cardboard Kreise, organic waste is only split into Dorf and Berg (incl. Industrie).

### Schaffhausen

The city of Schaffhausen publishes its Abfallkalender in the [anthrazit app](https://m.stadt-schaffhausen.ch/index.php?apid=917954978) (like Winterthur and Schlieren).
Each waste type has its own tours: Hauskehricht and Grünabfall (Tour 1 to 12), Papier (Tour 1 to 5), Karton and Altmetall (one tour per weekday).
The page of a tour lists its dates and its streets (some streets are split by house numbers, e.g. `Alpenstrasse 1-115`), so the street is the `area`.
The script [`schaffhausen.py`](https://github.com/metaodi/openerz/blob/main/csv/schaffhausen/schaffhausen.py) reads the dates and streets from the HTML page of each tour:
the iCalendar of a tour (`/appl/ical.php?apid=<tour>`) also contains cancelled dates (e.g. Easter Monday), only the page marks them as exceptions.
As in the REAL regions the calendar is cached per tour (`area` = tour id, e.g. `waste-6` or `metal-mo`) and the mapping street -> tours separately (`cache/schaffhausen_areas.csv`),
each street belongs to one tour per waste type. The pages only list future dates, older dates are kept from the cache.
The Giftsammlung (`special`) is valid for the whole city.
The Kartonsammlung Altstadt (every Thursday at the collection points of the Altstadt, on holidays the day before) has no dates in the app:
the script generates them as tour `cardboard-altstadt` for the streets of Hauskehricht Tour 6 (Altstadt), the holidays are taken from the exceptions of the other tours.

The stations are the [Sammelstellen](https://m.stadt-schaffhausen.ch/index.php?apid=1493269045&apparentid=917954978) of the app (oil, glass and cans/alu per collection point, maintained manually in `schaffhausen_stationen.csv`).

### A-Region (Appenzell, St. Gallen)

The [A-Region](https://www.a-region.ch) (Abfallregion St. Gallen-Rorschach-Appenzell) publishes the waste calendar of its municipalities in the [anthrazit app](https://www.a-region.ch/index.php?apid=13875680) (like Schaffhausen and Schlieren).
The script [`a-region.py`](https://github.com/metaodi/openerz/blob/main/csv/a-region/a-region.py) writes the CSVs of 35 municipalities:
the cantons of Appenzell Ausserrhoden (18 of 20 municipalities, Reute and Walzenhausen are not part of the A-Region), Appenzell Innerrhoden (`appenzell`, the Innerer Landesteil), St. Gallen (`andwil`, `berg-sg`, `eggersriet`, `gaiserwald`, `goldach`, `haeggenschwil`, `moerschwil`, `muolen`, `rorschach`, `rorschacherberg`, `thal`, `tuebach`, `untereggen`, `waldkirch`, `wittenbach`) and `horn` (Thurgau).
Every category of a municipality (or every sub area of a category) has an ICS feed (`https://www.a-region.ch/appl/ical.php?apid=<id>`), the ids are listed in the script.
Waste and bulky goods are collected together (Hauskehricht / Sperrgut), paper and cardboard together (except Waldkirch). Categories without a matching waste type (Christmas trees, textiles, electrical appliances, construction waste, ...) are not imported.
If a category is split into areas (e.g. `Teilgebiet West` and `Teilgebiet Ost` in Teufen, the collection day in Herisau or the localities in Thal and Appenzell), the area is the `area`; categories for the whole municipality have no area.
The feeds only contain dates from today on (the first dates of 2027 are already published), older dates are kept from the cache.
Steinach has no categories in the app yet and is not included, in Gais the feeds of two areas have no dates yet.

The map of the app has no collection points (the category «Sammelstellen» is empty in all municipalities), the stations are taken from [recycling-map.ch](https://recycling-map.ch/) with the script `a-region_stationen.py` (run manually).
The municipal collection points with at least one of the station types (mapping of the materials in `openerzpy/stations.py`) are assigned to the region by the community of the point. The list may be incomplete (e.g. the Giftsammelstelle in Trogen has none of these materials, Oberegg is not part of the regions).

### ZAKU (Kanton Uri)

The 19 municipalities of the canton of Uri publish their collection dates in the [Sammelkalender of ZAKU](https://zaku.sammelkalender.ch/) with a JSON API.
The script [`zaku.py`](https://github.com/metaodi/openerz/blob/main/csv/zaku/zaku.py) writes one region per municipality, the areas are the Sammelgebiete.
The stations are taken from [recycling-map.ch](https://recycling-map.ch/) with the script `zaku_stationen.py` (run manually).

### Zell ZH

Zell publishes a yearly [Recyclingkalender as PDF](https://www.zell.ch/_docn/7374817/Recyclingkalender_2027.pdf) with a [summary of the collection dates](https://www.zell.ch/_docn/7374781/Recyclingkalender_2027,_Zusammenfassung_Daten_Sammeltage.pdf).
The data is transferred manually into rules in the config file [`zell.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zell.yml).
Waste and bulky goods are collected every Friday, in the hamlets Lettenberg, Obere Rüti, Garten and Schooren only in odd weeks; there is no organic waste collection in Garten and Schooren, and only every two weeks from April to October in Lettenberg and Obere Rüti.
This gives the areas `zell`, `lettenberg / obere rüti` and `garten / schooren`. Since 2027, paper and cardboard are no longer collected at the roadside.
The stations are taken from the PDF and the [collection points on the municipality website](https://www.zell.ch/abfallorte).

### Zollikon

Zollikon publishes a yearly [Entsorgungskalender as PDF](https://www.zollikon.ch/_docn/6410276/Entsorgungskalender_2026.pdf) (the file name says 2026, but it contains the calendar 2027)
with the rules per waste type and a year overview. The data is transferred manually into rules in the config file [`zollikon.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/zollikon.yml).
The dates of the mobile collection points in Zollikerberg (Sennhof and First) are available as waste type `mobile`, the stations are taken from the map of collection points in the PDF.

### Wettingen

Wettingen publishes a yearly [Entsorgungskalender as PDF](https://www.wettingen.ch/_docn/3384614/2022_Entsorgungskalender_Web.pdf) (despite the file name, it contains the dates of the current year).
The data is transferred manually into rules in the config file [`wettingen.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/wettingen.yml).
Waste and bulky goods are collected once a week, either on Tuesday or on Thursday depending on the address (areas `dienstag` and `donnerstag`).

### KVA Thurgau

The [Verband KVA Thurgau](https://www.kvatg.ch/) collects the waste in 70 municipalities of the cantons of Thurgau and Schaffhausen
and publishes a yearly [Entsorgungsplan per municipality](https://www.kvatg.ch/fuer-private/entsorgungsplaene/)
(PDF, `https://www.kvatg.ch/fileadmin/user_upload/Entsorgung/Entsorgungsplane_<jahr>/<Gemeinde>_EP_<jahr>_KVA_Web.pdf`).
The data is transferred manually into rules in one config file per municipality (e.g. [`frauenfeld.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/frauenfeld.yml)):
the weekly waste collection (Kehricht, per area if the municipality has several collection days), paper, cardboard, organic waste and chipping service.
Collections on public holidays are moved according to the [Vor- und Nachholregelung](https://www.kvatg.ch/fuer-private/entsorgung/kehrichtsammeldienst/) of the KVA
(e.g. Karfreitag → Saturday, Ostermontag → Tuesday). Municipalities with the same name as in other cantons get a suffix (`berg-tg`, `buerglen-tg`, `roggwil-tg`, `schlatt-tg`, `buch-sh`).
The Entsorgungspläne contain no structured list of collection points, so there are no stations for these regions yet.

### ZAB Bazenheid (Thurgau)

In the district of Münchwilen and in Wuppenau the waste is collected by the [Zweckverband Abfallverwertung Bazenheid (ZAB)](https://zab.ch/).
The municipalities publish a yearly Abfall-Agenda (PDF) with the same layout: the weekly collection with its weekday and holiday rules
and a table «Sammlungen» with one column per month (paper and cardboard, metal, organic waste, chipping service).
Household waste goes into the underground containers (Unterflurbehälter, UFB), the weekly tour only collects bulky goods and commercial containers,
therefore the weekly collection is mapped to `bulky_goods`.
The data is transferred manually into rules in one config file per municipality:
`bettwiesen`, `braunau`, `rickenbach-tg`, `sirnach` (paper per area), `tobel-taegerschen` (area `Thor` only on the first Thursday of the month),
`waengi`, `wilen-tg` (area `Ägelsee` only on the first Wednesday of the month) and `wuppenau` (hamlets every other week).
The stations are taken from the page «gezielt abliefern» of the Abfall-Agenda (`<region>_stationen.csv`).
`aadorf` (still with a weekly street collection of household waste), `eschlikon`, `fischingen` and `muenchwilen-tg` use the same layout, their Abfall-Agenden 2027 are linked on [zab.ch/sammelstellen](https://zab.ch/sammelstellen/).
`bichelsee-balterswil` ([Abfall-Agenda 2027](https://www.bichelsee-balterswil.ch/public/upload/assets/6554/Abfall-Agenda%202027.pdf), also on zab.ch) has the bulky goods tour on Thursday, in the area `Ifwil` on Tuesday, and since 2027 a collection of organic waste. The website of the municipality blocks automated requests (403).

### Stations of Dietlikon, Bülach, Höri, Nürensdorf, Rorbas, Kloten, Erlenbach, Herrliberg, Männedorf, Stäfa, Uetikon am See, Wallisellen, Hochfelden, Glarus, Glarus Nord, Glarus Süd, Glattfelden, Wil ZH, Schöfflisdorf, Unterengstringen, Schlieren, Oberengstringen, Birmensdorf, Urdorf, Volketswil, Schwerzenbach, Wollerau, Freienbach, Lufingen, Oberembrach, Opfikon, Feuerthalen, Dachsen, Buch am Irchel, Henggart, Stallikon, Wettswil am Albis, Rifferswil, Bonstetten, Wald ZH, Hinwil, Zollikon, Wettingen, Olten, Hägendorf, Starrkirch-Wil, Gunzgen, Schönenwerd, Däniken, Kappel (SO), Dulliken, Fulenbach, Rickenbach (SO), Lostorf, Zuchwil, Bettlach, Gerlafingen, Breitenbach and Solothurn

The stations of these regions are maintained manually in `<region>_stationen.csv`, based on the collection points listed on the municipality websites
(i-web: `/abfallorte` with one detail page per collection point) and in the waste calendars / leaflets.

### Nidwalden (KVV)

The [KehrichtVerwertungsVerband Nidwalden](https://www.suibr.ch/) (suibr.ch) publishes the [collection dates](https://www.suibr.ch/abfall/sammeldaten/) as one PDF per municipality and year.
The data is transferred manually into one rule config per municipality (e.g. [`stans.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/stans.yml)):
Beckenried, Buochs, Dallenwil, Emmetten, Ennetbürgen, Ennetmoos, Hergiswil, Oberdorf (`oberdorf-nw`), Stans, Stansstad and Wolfenschiessen.
Collection stations are taken from the [list of the association](https://www.suibr.ch/abfall/sammelstellen/), the temporary stations of Hergiswil from the [municipality website](https://www.hergiswil.ch/abfallorte).
The [online calendar](https://www.suibr.ch/online-services/sammelkalender/) of the association is not a data source of these configs. It was only used for a spot check of the 2027 dates (one street per municipality, plus Büren and Kehrsiten).
It knows special areas per street (e.g. `Stans-wie-Ennetbürgen`, `Hergiswil-Berg`, `Oberdorf-Älplersmatt`) that are not part of the PDFs and therefore not covered yet.

### REAL (Recycling Entsorgung Abwasser Luzern)

The 22 member municipalities of [REAL](https://real-luzern.ch/) publish their collection dates in the [REAL-Abfallkalender](https://real-luzern.ch/abfall/abfallkalender/).
The script [`real.py`](https://github.com/metaodi/openerz/blob/main/csv/real/real.py) downloads the calendar of each tour as ICS
(`?abfk_calendar_download=1&calendar[tourId]=<tour>&calendar[year]=<year>&calendar[format]=ics` plus one parameter per waste type) and writes 20 regions:
Adligenswil, Buchrain, Dierikon, Dietwil, Ebikon, Emmen, Gisikon, Horw, Inwil, Kriens, Luzern, Malters, Meggen, Meierskappel, Root (with Honau as area), Rothenburg, Schwarzenberg, Udligenswil, Vitznau and Weggis (with Greppen as area).

Most municipalities have a single tour. In Horw, Inwil, Kriens, Luzern, Malters and Rothenburg the tour depends on the street (some streets are split by house numbers, e.g. `Haldenstrasse 4-34 gerade`),
so the street is the `area`. The tour of each street is read from the calendar page (`?gemid=<municipality>&strid=<street>`).
To keep the cache small, these regions cache the calendar per tour (`cache: calendar`, `area` = tour id) and the mapping street -> tour separately (`cache: areas`, `cache/<region>_areas.csv`).
`csv/<region>/<region>.csv` (one row per street) is generated from both, the refresh workflow compares `<region>_tours.csv` and `<region>_areas.csv` with the cache (see `compare_data.py`).

The stations are taken from [recycling-map.ch](https://recycling-map.ch/), which REAL refers to for its collection points, with the script `real_stationen.py` (run manually).
According to the [Merkblatt Ökihöfe](https://real-luzern.ch/wp-content/uploads/2025/06/Merkblatt_Oekihoefe_REAL_2025.pdf) all Ökihöfe and the Recyclingcenter Ibach take oil, glass, metal and textiles. The other types are only set if they are listed on recycling-map.ch, otherwise they stay empty (unknown).

### ZEBA (Kanton Zug)

The 11 municipalities of the canton of Zug publish their collection dates in the [Sammelkalender of ZEBA](https://www.zebazug.ch/entsorgen/daten/sammelkalender)
(Zweckverband der Zuger Einwohnergemeinden für die Bewirtschaftung von Abfällen), the app [zeba.sammelkalender.ch](https://www.zeba.sammelkalender.ch/) with a JSON API.
The script [`zeba.py`](https://github.com/metaodi/openerz/blob/main/csv/zeba/zeba.py) writes 11 regions:
Baar, Cham, Hünenberg, Menzingen, Neuheim, Oberägeri, Risch, Steinhausen, Unterägeri, Walchwil and Zug.

Each address belongs to a collection area (Sammelgebiet, `kunden_WANN_auswahl_form.php?optGem=<id>&fuerStr=1`), the dates of an area
are read per year from `kunden_sammlung_ausw_cont.php?nGem=<id>&nSage=<area>&jahr1=<year>`.
Addresses with an underground container (Unterflurcontainer, `ausnahmeMeldung_desktop.php?nSage=<area>&nStr=<address>`) have no street collection of waste.
The tour is therefore the Sammelgebiet with or without waste (`<id>` and `<id>-ufc`) and the `area` is the street,
split by house numbers where the addresses of a street belong to different tours (e.g. `Altgasse 30-42a gerade`).
As for REAL, the calendar is cached per tour (`cache: calendar`) and the mapping street -> tour separately (`cache: areas`).
Ökimobil (mobile collection of special waste) is mapped to `special`, Häckseldienst to `chipping_service`, Sperrgut to `bulky_goods`.

The stations are taken from [recycling-map.ch](https://recycling-map.ch/) with the script `zeba_stationen.py` (run manually).
The list is incomplete: ZEBA shows all Quartiersammelstellen only in the map of [geodatenonline](https://go.geodatenonline.ch/zeba/).

### Obwalden

The household waste of the 7 municipalities of the canton of Obwalden (`alpnach`, `engelberg`, `giswil`, `kerns`, `lungern`, `sachseln` and `sarnen`) is collected by the [EZV Obwalden](https://www.ezvow.ch), which publishes one [PDF calendar per municipality](https://www.ezvow.ch/kehrichtabfuhrtage.html).
The data is transferred manually into rules in the config files in `config/regions/`, including the replacement dates of the calendars.
No dates for other kinds of waste were found, they are brought to the collection points. The stations are taken from the pages of the collection points on ezvow.ch.

### Graubünden: AVM Mittelbünden

`csv/avm/avm.py` reads the calendar of the [AVM](https://abfall.avm-gr.ch/) (waste, cardboard and paper) for 30 municipalities,
the localities are the areas. The online calendar lacks the cardboard collection 2027 for some localities: `csv/avm/avm_zusatz.yml`
adds it, together with the special waste collection, from the PDF plans of the AVM (to be updated by hand every year).
Collection stations are taken from the leaflets and websites of the municipalities.

### Graubünden: Region Maloja

Rules from the joint collection plans (PDF) of the [Region Maloja](https://www.regio-maloja.ch/abfallbewirtschaftung),
which run from June to May. Collection stations are taken from the websites of the municipalities.

### Graubünden: Davos
Davos is maintained as rules in [`davos.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/davos.yml), based on the [Abfallkalender 2027](https://www.gemeindedavos.ch/_doc/7412896) (PDF, the `_doc` id changes every year) and the page [Sammeltouren](https://www.gemeindedavos.ch/_rte/regelmaessigeranlass/4207).
Household waste and bulky goods are collected on Monday/Thursday (`tour a`) and Tuesday/Friday (`tour b`), also on holidays, and once a week in three outlying areas. Paper and cardboard are listed as dates, Christmas trees and shrub cuttings are organic waste. The glass collection for restaurants is left out.
The stations are taken from [/abfallorte](https://www.gemeindedavos.ch/abfallorte).

### Graubünden: Moesano (CRER)
Buseno, Calanca, Cama, Castaneda, Grono, Lostallo, Mesocco, Rossa, Roveredo, San Vittore, Santa Maria in Calanca and Soazza are maintained as rules, based on the [calendar](https://www.crer.ch/discarica-sorte/calendari) (PDF) of the Corporazione dei Comuni del Moesano.
The household waste row "Calanca" of the calendar is applied to the whole valley (Buseno, Calanca, Castaneda, Rossa and Santa Maria in Calanca).
The stations are taken from the [inventory sheets](https://www.crer.ch/servizio-rifiuti/il-tuo-comune) of the collection points (2019).

### Graubünden: Prättigau, Surselva, Flims, Malans and Vaz/Obervaz
Breil/Brigels, Conters, Falera, Fideris, Flims, Jenaz, Klosters, Küblis, Laax, Luzein, Malans, Safiental, Schiers, Schluein, Seewis, Sumvitg, Tujetsch and Vaz/Obervaz are maintained as rules, based on the waste pages and leaflets of the municipalities (sources in the comments of the region configs), because there are no yearly calendars for 2027.
Only Luzein (next working day) and Safiental (no collection) publish a rule for public holidays. For the others the collections run through and the description points this out.
Seewis has no household waste collection (Molok containers). For Vaz/Obervaz only cardboard is included, because the day of the household waste collection is not published.
The stations are taken from the same sources.

### Graubünden: Trimmis
The collection dates are read from the [online waste calendar](https://www.trimmis.ch/abfallkalender) (Drupal `fullcalendar_view`, JSON in the Drupal settings) by `csv/trimmis/trimmis.py`. The dates of the paper collection are not published.
The stations are taken from the [waste disposal page](https://www.trimmis.ch/versorgung/entsorgung/abfallentsorgung) and the waste calendar 2026.

### Thun

The city of Thun publishes its «Digitaler Abfallkalender» as one ICS file per street (section), linked as «ICS-Datei» on the [waste page](https://www.thun.ch/abfall). The files contain single dates, including the collections moved because of holidays.
The script [`thun.py`](https://github.com/metaodi/openerz/blob/main/csv/thun/thun.py) reads the ~350 files (with a pause between the requests, minimum interval in `.github/refresh_intervals.yml`) and groups the dates per waste type into tours (household waste Di/Do/Fr/Di + Fr, paper and cardboard Kreis 1/2, weekly cardboard in the old town, organic waste on Tuesday instead of Monday in some streets in spring). The calendar is cached per tour, the mapping street -> tours separately (`cache: areas`, as for `chur`).
The dates of 2027 match the street directory and the table of paper and cardboard in the [Abfallkalender 2027](https://www.thun.ch/_docn/7417678/Abfallkalender_TBA_2027_web.pdf) (PDF). Bulky goods (with a Sperrgutmarke) are collected with the household waste; the Bring- und Holtage are left out.

The stations are taken from [recycling-map.ch](https://recycling-map.ch/) with the script `thun_stationen.py` (run manually).

### Chur

The dates are taken from the collection plan 2027 (PDF, https://www.chur.ch/_doc/7415059, in `csv/chur/chur.py`), the mapping
street -> tour from https://www.chur.ch/abfallstrassenabschnitte. Collection stations from https://www.chur.ch/abfallorte and the plan.

### Landquart

Rules from the waste calendar 2027 (https://www.landquart.ch/dl/38301/), collection stations from the calendar and
the leaflet https://www.landquart.ch/dl/1219/.

### Maienfeld

Rules from the preliminary version of the waste leaflet 2027, see https://www.maienfeld.ch/entsorgung.

### Samnaun

Paper collection from the table on https://www.samnaun.swiss/abfalldaten (`csv/samnaun/samnaun.py`),
collection stations from https://www.samnaun.swiss/abfallorte.

### Courtepin

Courtepin publishes a yearly «Plan de ramassage des déchets» as PDF per village (Barberêche, Courtaman, Courtepin, Villarepos, Wallenried) on the [website](https://courtepin.ch/gestion-des-dechets/).
The dates are icons in a day grid, red cells are replacement dates. The rules and date lists are in the config file [`courtepin.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/courtepin.yml), the stations come from MEMODéchets.

### Tafers

Tafers publishes a yearly Abfallkalender as PDF per Ortsteil (Tafers, Alterswil, St. Antoni) on the [website](https://www.tafers.ch/_rtr/publikation_653926).
The rules are in the config file [`tafers.yml`](https://github.com/metaodi/openerz/blob/main/config/regions/tafers.yml), the stations come from the overview PDF («Wohin mit den Abfällen?») and `/abfallorte`.

### Haldimann AG (Seebezirk and Bern)

Municipalities (Fribourg): Courgevaux, Cressier (FR), Fräschels, Greng, Gurmels, Kerzers, Kleinbösingen, Meyriez, Misery-Courtion, Muntelier, Ried bei Kerzers.

Municipalities (Bern): Ferenbalm, Finsterhennen, Gurbrü, Kriechenwil, Münchenwiler, Siselen, Treiten, Wileroltigen.

[Haldimann AG](https://www.haldimannag.ch/removal-plans) in Murten collects the waste in the Seebezirk (Fribourg) and in neighbouring municipalities in the canton of Bern.
Its portal `abfuhrplan.haldimannag.ch` creates a PDF per place and year. `csv/haldimann/haldimann.py` reads the positions of the symbols in the PDF and their meaning from the legend (with `pypdf`), an unknown symbol is an error.
To add a municipality, add the id of the place (value in the form) to the script and create the config.
Gurmels has one plan per village (area), including Ulmiz, which is part of Gurmels since 2026.

In Ferenbalm, Finsterhennen, Gurbrü, Siselen, Treiten and Wileroltigen the portal only has the organic waste. The other dates are rules in the config, based on the
[calendar of Gurbrü](https://www.gurbrue.ch/Leben-Wohnen/Abfallentsorgung/) and the pages of [Siselen](https://www.siselen.ch/verwaltung/dienstleistungen) and [Finsterhennen](https://finsterhennen.ch/entsorgung/hauskehricht).
For Ferenbalm, Treiten and Wileroltigen there is no published source for 2027 yet, so **the dates for waste are missing**.

The stations come from [recycling-map.ch](https://recycling-map.ch/), except the Multisammelstelle Chatoney for Meyriez and Greng ([website of Greng](https://www.greng.ch/de/informationen/abfallentsorgung)); plastic in Muntelier and Kerzers is taken from their website and leaflet.
Finsterhennen and Siselen share one station, its list comes from the leaflet of the two municipalities. For Wileroltigen no station is known.

### Canton of Ticino: Bissone, Chiasso, Locarno, Mendrisio, Morbio Inferiore and Muralto

The dates are rules in the config files in `config/regions/`. In the PDF calendars (except Mendrisio) they are only shown as symbols and colours and were read per day.

- `bissone`: [Calendario ecologico 2027](https://bissone.ch/wp-content/uploads/2026/12/Calendario-e-modalita-per-la-consegna-dei-rifiuti-2027.pdf) (PDF), only organic and special waste. Stations from the [website](https://bissone.ch/gestione-dei-rifiuti/), including the Ecocentro Valmara in Melano.
- `chiasso`: [Calendario ecologico 2027](https://www.chiasso.ch/wp-content/uploads/2026/11/Calendario-ecologico-Chiasso-2027.pdf) (PDF), rules on the [website](https://www.chiasso.ch/ambiente-territorio-sicurezza/ambiente/rifiuti/). The two areas (carta 1 and carta 2) only apply to paper and cardboard, their borders are only shown on a map. Stations from the same PDF and the website.
- `locarno`: [Calendario rifiuti 2027](https://www.locarno.ch/files/documenti/Calendario_rifiuti_2027.pdf) (PDF), two areas for organic waste. Household waste is only collected at the Ecopunti, so there are no dates. The stations (Ecocentro and 18 Ecopunti) come from the same PDF, their postcodes are assumed.
- `mendrisio`: flyer «Calendario ecologico 2027» (PDF, linked on the [website](https://mendrisio.ch/de/home/vivere-e-visitare/ambiente/rifiuti/tipologia-e-smaltimento.html)), one area per quartiere. The website blocks automated requests, so the PDF has to be downloaded by hand. Salorino, Somazzo and Tremona only have containers for household waste, for Cragno the weekday is not published. The stations come from [recycling-map.ch](https://recycling-map.ch/) (`csv/mendrisio/mendrisio_stationen.py`, run by hand).
- `morbio-inferiore`: [Calendario ecologico 2027](https://www.morbioinf.ch/Calendario-ecologico-2027-f5628e00) (PDF). Household waste (Monday and Friday, bags into containers) is only described in words, without a rule for holidays, so these dates are dropped. Stations from the guide on the [website](https://www.morbioinf.ch/Rifiuti-5ebcd300).
- `muralto`: [Calendario per la raccolta separata dei rifiuti 2027](https://www.muralto.ch/Calendario-per-la-raccolta-rifiuti-Italiano-2027-30bbd800?i=1) (PDF), two areas (Zona Nord and Zona Sud) for paper, cardboard and organic waste. Bulky goods are only accepted at the Ecocentro on the listed dates.

### Canton of Vaud: Aubonne, Bex, Bourg-en-Lavaux, Bussigny, Etoy, Founex, Gimel, Gland, Lucens, Penthalaz and Rolle
All sources are listed in the comments of the region configs.

- Bussigny: rules from the leaflet "Bussitri, Info déchets 2027" (PDF with symbols). The website blocks automated requests, the PDF has to be downloaded by hand. The monthly glass collection is included as `glass`.
- Gland: rules from the calendar 2027 (PDF with coloured cells, areas `Nord` and `Sud`). Three Mondays and Tuesdays (May 31, August 30 and 31) are not coloured in the calendar and were added according to the weekly rule on the website.
- Penthalaz: only organic waste (calendar 2027 as an image), no collection stations.
- Bex: rules from the Guide des déchets 2027 of MEMODéchets (3 sectors). The dates of the app contradict the guide and are not used.
- Lucens: tour 4131 in `csv/memodechets/memodechets.py`, split into 3 areas according to the annex of the municipality.
- Aubonne, Bourg-en-Lavaux, Etoy, Founex, Gimel and Rolle: rules from the websites, there is no calendar for 2027. Only Founex (next working day) and Gimel (day before) publish a rule for public holidays, for the others the description points this out.

### Renens

The dates come from the PDF [«Info-Déchets 2027»](https://www.renens.ch/media/document/0/info-dechets-2027.pdf) of the city (coloured dots, read per day), the stations from the same PDF. The two areas (Zone 1 and Zone 2) only apply to household waste, the streets are listed in the config.
The robots.txt of the website excludes Claude, so the PDF has to be downloaded by hand. The monthly glass collection is included as `glass`.
