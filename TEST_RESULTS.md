# Výsledky ověření Color2Mesh

## v1.3 – Color Processing 2.0 · interní sestavení 1.30.0

### Závěrečná kontrola sestavení

- **Regrese:** prošlo 98 z 98 testů `unittest discover -s tests` ve Windows. Kontroly syntaxe klienta, lokalizace, novinek, workeru, aktualizací a `offline.js` prošly. Oba průchody `tests/api_smoke.py` na místním serveru ověřily náhled a stažení platného archivu 3MF (ukázka a nahraný PNG s vyhlazením).
- **Chrome, lokální server a statický web v podadresáři:** automatizovaná kontrola v dočasných profilech. Záhlaví i první položka novinek zobrazily v1.3. Prošla čeština a angličtina, obě témata, průhledná ukázka, přepnutí originálu a výsledku, obnova náhledu, stažení PNG a 3MF. Na stejném portrétu vrátily obě verze stejné palety pro každou ze čtyř metod při pěti barvách. Ověřena silná ochrana, vypnutí potlačení šumu a návrat k výchozím hodnotám se zachováním náhledu. Testy jádra pokryly šum, malé akcenty, kontrastní detaily a optimalizaci volných míst při zámcích.
- **Geometrie:** interaktivní ořez a výběr priority kapátkem na lokálním serveru. Změny zaoblení, prahu průhlednosti, otvorů, vyhlazení a odsazení zachovaly paletu včetně nepoužitých barev, zámků, filamentu z katalogu, ručních změn a barev podkladu, rámečku a odsazení. Ruční detekce po změně obrysu vynechala skrytý roh a při změně prahu ze 180 na 50 přidala odstín s alfa 75. Kontrola sledovala požadavky na detekci i výsledné barvy.
- **Projekty:** otevření osmi syntetických archivů se základními poli a čísly formátu 1–8 zachovalo paletu a nastavení. V Chromu prošlo uložení a opětovné načtení upraveného projektu formátu 8 lokálně i offline. Starší formáty pokrývají také testy migrace. Historické soubory všech uživatelských konfigurací nebyly k dispozici.
- **Web:** na lokálním statickém serveru se aplikace sama obnovila ze sestavení 1.29.2 na 1.30.0 po vyžádání kontroly aktualizace v prohlížeči. Po načtení závislostí, odpojení sítě a obnovení stránky prošla kontrola nové cache, import PNG, detekce, úpravy modelu, projekt a export 3MF.
- **Export:** regresní sada ověřila standardní strukturu 3MF i variantu pro EasyPrint včetně seskupení 95 oddělených oblastí do čtyř materiálových dílů, metadat, rozměrů a objemu. V místním Chromu vznikl přes rozhraní pro slicer soubor pro ukázkový portrét (9 materiálů, 139 148 trojúhelníků). Ověřeny oba překlady titulku dialogu. Kontrola skončila před odesláním souboru.
- **Rozsah:** automatizace v místním Chromu. Živý import do EasyPrint, samostatný slicer, fyzický tisk a nasazení na veřejný web zůstávají mimo ověření. Při kontrole sestavení nebyla zjištěna chyba vyžadující změnu převodu.

### Srovnání s dřívějšími výsledky

- Z dokončeného vývoje E01–E08 a finální validace K10 vychází volba jádra. Původní integrace ověřila 504/504 palet včetně pořadí HEX a 480/480 starších kontrol. V tomto sestavení proběhla jen bodová kontrola jednoho referenčního vstupu se čtyřmi barvami. Všechny čtyři metody vrátily shodné HEX ve stejném pořadí. Soukromá data zůstala mimo projekt.
- **C1:** při aktivním obrysu se změnil vzorek. Odstíny mimo obrys, průhledné mezery a otvory se do histogramu nezapočítají. Po samotné změně geometrie uvidíte původní paletu až do nové detekce.
- **C2:** pevné priority rezervují místa a ovlivní výběr dalších odstínů. Starší porovnání bez priorit před C3 zachovalo 504 palet a 60 konfigurací Výrazných barev.
- **C3:** při pěti a více barvách se mohou změnit výsledky metod Fotografie a Výrazné barvy. Ochrana kontrastních nebo sytých detailů může zlepšit místní věrnost za cenu mírně vyšší chyby jinde. Ve dřívější kontrole 36 kombinací portrétů se změnilo 15 palet. Při vypnuté ochraně Výrazných barev platí výběr C2. Počet Auto a přesné barvy mají dosavadní pravidla. Podrobnosti jsou v historických záznamech níže.
- Celý výzkum a výkonnostní benchmark se podle zadání neopakovaly. Údaje z předchozích etap nepředstavují nové měření rychlosti sestavení 1.30.0.

## v1.3-dev · 1.29.2 – Zachování palety při změně obrysu

- Automatizovaný průchod v Chromu na místním serveru i statickém webu s obrázkem RGBA 100 × 100 px. Červený čtverec 10 × 10 px v rohu po maximálním zaoblení zmizel z motivu, v paletě zůstal až do použití tlačítka **Použít obarvení**. Návrat k obdélníku a nové obarvení červenou obnovily.
- Změny rozměrů, poloměrů, prahu průhlednosti, otvorů, vyhlazení, odsazení a rámečku obnovily náhled bez požadavku na detekci. Kontrola zahrnovala pořadí barev, zámek, filament z katalogu, ručně přidaný odstín, přebarvenou oblast a barvy podkladu, rámečku a odsazení. Prošlo uložení a otevření projektu, stažení 3MF i přepnutí české a anglické nápovědy.
- Ruční detekce při prahu 180 vynechala zelenou s alfa 75, při prahu 50 ji zahrnula. Plně průhledná oblast se do výběru nedostala. Potvrzený interaktivní ořez automatické palety vyvolal jednu detekci. Místní test navíc ověřil prioritu nabranou kapátkem. Statická verze po obnovení bez sítě použila mezipaměť 1.29.2 včetně převodního jádra.
- Prošlo 27 cílených testů (6 statický web, 8 priority, 5 projekty a 8 detekce K10) a kontrola syntaxe změněných skriptů. Rozsah odpovídá opravě klienta. Benchmark a import do externích slicerů nebyly součástí ověření.

## v1.3-dev – Color Processing 2.0 · etapa C3 · interní sestavení 1.29.0

### Místní ověření integrace (Windows)

- **Sestavení:** na čisté větvi `develop/v1.3` v sestavení 1.28.0 prošel `git apply --check`. Kandidát C3 se aplikoval bez úprav algoritmu. Převodní jádro, záhlaví a offline cache používají 1.29.0, veřejně zůstává v1.3-dev.
- **Cílená regrese:** prošlo 47/47 testů (6 C3, 15 K10, 8 priorit, 12 projektů, 6 Pages). Prošla syntaxe `web/i18n.js`, `web/releases.js`, `offline.js` a workeru. Dodaný skript `check_transport.py` na místním HTTP serveru potvrdil 8/8 shod palety, náhledu a statistik proti nativnímu JSON adaptéru pro obdélník a obrys z průhlednosti.
- **Kalibrace:** při pěti barvách a silné ochraně Výrazných barev (12, potlačení šumu zapnuté) nativní Python i Chrome s Pyodide vybraly souvislý akcent `#A0102A` bez izolované `#FF00FF`. Při síle 0 byly na syntetické kalibraci a portrétu H01 HEX včetně pořadí a lokální PNG náhledu bajtově totožné s C2 ze sestavení 1.28.0.
- **Chrome a statický web:** v dočasné kopii pod cestou aplikace se původní 1.28.0 po výměně souborů aktualizovala na 1.29.0. Ověřena česká i anglická nápověda metod Fotografie a Výrazné barvy. Po načtení knihoven, odpojení sítě v prohlížeči a znovunačtení stránky skutečný worker Pyodide zpracoval nový průhledný PNG. Prošel výřez, obrys podle průhlednosti, nová detekce se zámkem a šesti barvami i uložení a otevření projektu se shodným výřezem, paletou, zámkem, nastavením a náhledem.
- **Výstupy:** v Chromu online i offline staženy PNG a standardní 3MF. Oba archivy prošly kontrolou ZIP, měly sestavu s díly a trojúhelníky. Dekódované pixely vložených náhledů odpovídaly samostatnému PNG.
- **Čas:** medián tří měření v ms pro pět barev, Výrazné barvy, síla 12, potlačení šumu zapnuté. Python měří samotnou `palette.detect`. Chrome na PC měří volání `palette` včetně předání do zahřátého workeru a zpět. Bez startu knihoven, výpočtu náhledu a exportu.

| Vstup | Python | Chrome / Pyodide |
| --- | ---: | ---: |
| Syntetická kalibrace 192 × 192 px | 20,1 | 46,3 |
| Portrét H01 768 × 768 px | 352,1 | 554,0 |

- **Rozsah:** automatizované ověření v desktopovém Chromu na místním serveru. Bez měření na fyzickém telefonu, veřejného nasazení, živého importu do sliceru či EasyPrint a bez fyzického tisku. H01 je samostatný měřicí vstup. Dodané výsledky portrétů a plného benchmarku níže jsem znovu neměřil.

### Dodané výsledky kandidáta (Linux)

- 98/98 testů `unittest discover -s tests`, včetně šesti nových testů C3. Syntaxe změněných skriptů JS prošla. HTTP API a nativní JSON adaptér webového workeru: 8/8 kombinací (shodné palety a PNG náhledy i statistiky). Skutečný Pyodide nebyl spuštěn.
- C3 je lokální analýza kontrastů, nikoli rozpoznávání obličeje. Fotografie zohledňují tónové detaily, Výrazné barvy chybějící syté odstíny. Při pěti a více odstínech se hodnotí alternativy vůči K10 s globálními a prostorovými limity. Omezení se týkají histogramu vzorku, nikoli finálního tiskového rastru. Zůstává počet odstínů, přesné barvy, Auto, C2 s výslovnými prioritami, původní rasterizace a .c2m formát 8.
- 36 párových konfigurací tří uživatelských portrétů: 15 změněných palet. ΔE₀₀ na manuálně vybraných zdrojových pixelech zubů/rtů se v 11 případech zlepšilo, ve 25 zůstalo shodné. Cyklistka, Fotografie 5: ΔE detailu 13,488 → 5,258, shoda světlé třídy 0 → 100 %, ΔE celého výřezu obličeje 9,443 → 10,432. Dívka s pozadím, Fotografie 9: shoda červené třídy 0 → 93,2 %, ΔE obličeje 6,848 → 6,672. Dívka s průhledností, Výrazné standardní 9: shoda 0 → 70,0 %, ΔE obličeje 9,082 → 8,932. Při některých nízkých počtech zůstává akcent nezachován (např. průhledný portrét, Výrazné silná 5) – využít C2. Hodnocený výřez není segmentace, shoda třídy není pixelová přesnost celého obrazu.
- 15 PNG z původního benchmarku, 90 párových konfigurací (5/8 barev, Fotografie, Výrazné standardní a silná), 180 skutečných převodů. 81/90 shodných palet včetně pořadí, změněné byly zejména fotografické konfigurace. Průměrná změna ΔE +0,024, SSIM −0,00120, F1 hran +0,00023. Nejvyšší jednotlivé zhoršení ΔE +0,669. V obou kalibracích vzácné červené 12/12 shodných výsledků shody třídy. Medián detekce 144,3 → 215,4 ms v souběžném nativním Linux testu, ne měření na mobilu nebo v Pyodide.
- Rozsah: šlo o kandidáta proti uživatelovu exportu C2. Původní repozitář a GitHub neměněny. Chromium nebyl spustitelný; skutečný webový worker, aktualizace cache a odezva na mobilu se ověří místně. Živý slicer, EasyPrint ani fyzický tisk nebyly ověřeny. Soukromé obrázky a podklady benchmarku zůstávají mimo repozitář.

## v1.3-dev – Color Processing 2.0 · etapa C2 · interní sestavení 1.28.0

### Místní integrace na Windows

- **Zdroj:** kontrola `git apply --check` proti čistému sestavení 1.27.0 na `develop/v1.3` prošla. Patch aplikován bez změny algoritmu. Shodné označení `v1.3-dev` a interní číslo 1.28.0 v převodním jádru, HTML a offline cache.
- **Cíleně:** prošlo 41/41 testů (8 priorit, 15 K10, 12 projektů, 6 statického webu). Kontrola syntaxe všech čtyř změněných skriptů webu a `offline.js` prošla. Úplnou linuxovou regresi a referenční výpočty jsem podle zadání neopakoval.
- **Chrome a lokální server:** automatizované ovládání přes DevTools podle scénáře `ui_check.cjs` s dodaným syntetickým PNG. Kliknutí na zdroj během výběru potlačilo otevření systémové volby barvy. Vzorek uprostřed originálu dal `#E02538` a uzamkl řádek. Prošly Esc, opětovné stisknutí tlačítka, obě osy překlopení, ořez, odmítnutí průhledného pixelu a převod s obrysem podle průhlednosti.
- **Paleta a projekt:** vyzkoušeno 2, 5, 6, 8, 9 barev i Auto, obousměrná synchronizace zámků s katalogem, zachování vlastního názvu a odlišného cílového filamentu, odmítnutí tří zámků při limitu dvou, aktivace ručního řádku až po potvrzení, reset a obnova projektu formátu 8. Při nahrazení zdrojové barvy se změnil výchozí odstín v historii přebarvení, ale cíl, místo zásahu i možnost vrátit úpravu zůstaly zachované i po znovuotevření.
- **Rozhraní:** v Chromu ověřeny české i anglické popisky, obě témata a šířky 320, 375 a 1440 CSS px. Ovládací prvky palety se nepřekrývaly a panel nepřetékal. Mobilní šířky byly emulované.
- **Statický web v Chromu:** na místním serveru v podadresáři aplikace proběhla aktualizace 1.27.0 → 1.28.0. Po načtení knihoven jsem odpojil síť v Chromu a znovu načetl stránku. Worker Pyodide offline načetl průhledný PNG, po výběru červené barvy obnovil náhled s prioritou, uložil a otevřel projekt se zámkem a potvrdil novou detekci s obrysem z průhlednosti.
- **Portréty:** vizuální kontrola vložených náhledů v dodaném HTML pro Fotografie při pěti barvách. Dvě priority u průhledného portrétu zachovaly červené rty i odstín pleti, u cyklistky světlé zuby i odstín pleti. CSV dokládá použité palety. Zdrojové WEBP nebyly v sadě, takže jde o kontrolu dodaných výstupů, nikoli nový převod portrétů.
- **Rozsah:** bez živého importu do sliceru či EasyPrint a bez fyzického tisku. Podklady zůstaly mimo repozitář.

### Dodané výsledky kandidáta (Linux)

- **Regrese:** 92/92 testů v pracovní kopii sestavení 1.27.0 (Linux, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, Shapely 2.2.0). Kontrola syntaxe upravených JS prošla. Otestované nativní HTTP a nativní JSON adaptér workeru vracely shodné palety v 8/8 kombinacích režimů a obrysů. Nejde o reálný Pyodide.
- **Bez priorit:** 504/504 referenčních palet etapy A a 60/60 konfigurací etapy B beze změny včetně pořadí HEX. Neověřovány znovu všechny referenční PNG. Poslední ochranná podmínka se používá pouze při prioritních řádcích.
- **S prioritami:** na třech portrétech 36 kombinací s jednou prioritou, 18 se dvěma a 18 s původním vložením a ořezáním palety. Finální palety ověřeny proti produkčnímu detect, změněné náhledy znovu vytvořeny skutečným process. U 18 porovnání Fotografie/Výrazné barvy se 13 zlepšilo a 5 bylo shodných podle příslušného globálního váženého kritéria; to nezaručuje zlepšení každého detailu. U průhledného portrétu, Fotografie, 5 barev, dvě priority (rty a pleť) je shoda červeného odstínu rtů 91,6 %, oproti 0 % bez priorit. U cyklistky při pěti barvách a dvou prioritách ΔE₀₀ výřezu zubů 13,488 → 4,966. Rozlišení 0,4 mm/pixel, výška 200 mm, bez změny cílových filamentů. Vybraná místa jsou ruční ROI, nikoli segmentace obličeje.
- **Omezení původního ověření podkladů:** spustitelný Chromium v prostředí chyběl; skutečné klikání na kapátko, responzivní rozložení, práce s projektem přes UI, Pyodide a offline cache musí být ověřeny po integraci. Připraven test Playwright. Slicer, EasyPrint ani tisk nebyly ověřeny. Stav priorit používá dosavadní zámky formátu 8. Silné akcenty bez manuálního zásahu patří do C3.

## v1.3-dev – Color Processing 2.0 · etapa C1 · interní sestavení 1.27.0

### Dodané výsledky kandidáta (Linux)

- **Regrese:** 84/84 testů `unittest discover -s tests` v pracovní kopii archivu 1.26.0 (Linux, NumPy 2.3.5, SciPy 1.17.0, Pillow 13.0.0, Shapely 2.2.0). Kontrola syntaxe `web/i18n.js`, `web/releases.js`, `offline.js` a workeru prošla. Testováno mimo GitHub.
- **K10 bez obrysu:** 504/504 referenčních palet etapy A a 60/60 konfigurací etapy B včetně pořadí HEX. Šlo o porovnání palet, nikoliv nové porovnání všech PNG.
- **Maskovaná detekce:** ověřeny plně platná maska, mezery a otvory, skryté RGB, malý motiv, přesné barvy, původní rozhodnutí Auto, obrys s odsazením a rámečkem a API s pokročilými volbami.
- **Reálný portrét s průhledností:** 36 převodů (4–9 barev, čtyři metody a varianty akcentů/šumu), výška 200 mm, tryska a pixel 0,4 mm. U 34 z 36 kombinací kleslo průměrné ΔE₀₀ na výřezu obličeje; ve dvou vzrostlo (Vyvážená 6 a Výrazné barvy 8 při síle 0). Při pěti barvách Plochá grafika kleslo z 15,172 na 10,534; při šesti barvách Výrazné barvy z 14,160 na 8,661. Při osmi barvách Výrazné barvy (výchozí volby) se shoda červeného odstínu ve vybraných pixelech rtů zvýšila z 0 na 85,9 %. Nejde o sémantické rozpoznání rtů. Bez reálného projektu a filamentů uživatele.
### Místní ověření integrace (Windows)

- **Sestavení:** na větvi `develop/v1.3` prošla kontrola použitelnosti patche proti 1.26.0. Zdrojové změny převzaty beze změn. Záhlaví, převodní jádro a offline cache odpovídají vývojovému sestavení 1.27.0.
- **Cílené testy:** prošlo 49/49 testů včetně 15 testů K10, masek, obrysů, projektů a statického webu. Syntaxe lokalizace, přehledu novinek, offline skriptu a workeru prošla kontrolou Node.js.
- **Chrome (automatizovaně):** místní server i statický web s Pyodide zpracovaly syntetický průhledný PNG s otvorem. Pro pět barev byly při ochraně 0 bez potlačení šumu a 12 se zapnutým potlačením výsledné palety rozdílné a v obou případech odpovídaly místnímu Pythonu včetně pořadí. Náhled PNG zachoval otvor a ořízl průhledné okraje. Po uložení a otevření projektu se obnovil obrys, paleta, použité i čekající volby.
- **Offline:** v dočasné kopii statického webu na místním serveru se aplikace aktualizovala z 1.26.0 na 1.27.0. Po načtení knihoven, odpojení sítě v Chromu a obnovení stránky proběhly výše uvedené kontroly včetně výpočtu ve workeru a otevření projektu.
- **Rozsah:** převzatou linuxovou sadu, měření portrétu a úplné referenční srovnání jsem lokálně neopakoval. Živý import ve sliceru či EasyPrint a fyzický tisk nebyly předmětem ověření C1.

## v1.3-dev – Color Processing 2.0 · etapa B · interní sestavení 1.26.0

- **Referenční porovnání:** `tests/verify_k10.py --vivid` ověřil 60 konfigurací na čtyřech vstupech při 4, 5 a 8 barvách. Ve všech případech souhlasilo pořadí HEX i dekódovaný náhled. Při místním kódování PNG se lišily binární otisky proti externí sadě. Všech 12 výchozích kombinací (8, zapnuto) mělo stejné palety a bajtově shodné místně generované PNG s volbami i bez nich. Odpovídající externí reference etap A a B mají shodné SHA-256.
- **Chrome:** ověřeny volby, reset, klávesnice, čekající změny, ruční použití a zachování náhledu. Lokální aplikace vrátila pět očekávaných palet pro pět barev na snímku s izolovaným šumem. Ořez použil naposledy potvrzené nastavení, uložený projekt po otevření zachoval ruční odstín a uzamčený filament.
- **Statický web:** po odpojení prohlížeče od sítě a novém načtení proběhla detekce ve workeru, obnovení projektu s ručním přebarvením a exporty PNG i 3MF. Automatizovaná kontrola rozměrů ovládacích prvků zahrnula motivy, oba jazyky a šířky 320, 375 a 1440 px. Fyzický telefon nebyl součástí ověření.
- Výsledky etapy A jsou uvedené níže. Samostatnou řadu parametrů lze ověřit bez opakování základního benchmarku.

## v1.3-dev – Color Processing 2.0 · etapa A · interní sestavení 1.25.0

- **Regrese:** 75 testů prošlo. Ukázkový JPEG má při automatice sedm ploch. Test kontroluje všech sedm i při volbě devíti odstínů a v režimu Plochá grafika, kde K10 vybírá jiné reprezentanty. Prošla kontrola syntaxe upravených skriptů, workeru a offline mezipaměti.
- **K10:** produkční `palette.detect` vrátila shodné HEX ve shodném pořadí ve všech 504 případech, včetně 56 automatických počtů. Starší sada měla shodu 480/480. Porovnání s původní detekcí v1.2 prošlo u všech 36 kombinací obrysů, odsazení a rámečku i u 24 přesných, jednobarevných a drobných vstupů. Porovnávací skript `tests/verify_k10.py` vyžaduje externí podklady.
- **Náhled:** ze 504 PNG z `process` se v 141 případech shodl SHA-256 souboru. Dalších 362 náhledů mělo identické dekódované pixely při odlišném binárním zápisu. U jediného případu H04, Plochá grafika, 7 barev, se lišilo 3 × 3 pixelů z 750 × 750. Se stejnou paletou dala původní rasterizace v1.2 na stejném počítači bajtově totožný výsledek jako v1.3-dev. Lokální NumPy 2.5.5 a Pillow se zlib-ng se liší od referenčního prostředí s NumPy 2.3.5 na Linuxu. Kontrola celé sady proto hlásí odchylku.
- **Výkon:** pro pět barev vyšel v hlavní sadě nativní medián 43,2 ms. Zahřátý worker Pyodide v desktopovém Chromu na pěti snímcích a čtyřech metodách dosáhl mediánu 77,7 ms včetně předání požadavku. Po vynechání snímku s přesnými barvami 121,4 ms. Jde o dvě různé sady měření. Údaj prohlížeče nezahrnuje stažení knihoven, vytvoření náhledu ani export.
- **API a projekty:** místní HTTP server ověřil nahrání, 72 detekcí s ořezem i bez něj a šest chybných dotazů. API smoke prošel s ukázkou i souborem s vyhlazováním. Ověřen projekt formátu 1 bez nové detekce i přechod z otevřené verze v1.2 na nové sestavení s uložením a obnovou vlastní barvy.
- **Chrome:** lokální server a statický web, režim offline po obnovení, všechny čtyři metody, změna počtu, ruční odstín, historie přebarvení, otevření projektu, PNG a 3MF. Automatizovaná kontrola češtiny, angličtiny, motivů a šířky 375 px proběhla v dočasném profilu.
- **3MF:** u šesti motivů prošlo všech 12 exportů. Standardní varianta obsahovala jednu sestavu s pojmenovanými díly a EasyPrint jednu síť s indexy materiálů. Ověřeny protisměrné dvojice hran, nenulové plochy trojúhelníků, orientace, rozměry 100 × 100 × 1 mm a objem 10 000 mm³.
- **Rozsah:** skutečný starší telefon, živý import v EasyPrint a sliceru ani fyzický tisk nebyly ověřeny. Vývojová verze není publikovaná.

## v1.2 – User Interface & Workflow · interní sestavení 1.24.0

- **Regrese:** všech 68 testů `unittest discover -s tests` prošlo. Pokrývají mimo jiné úpravy obrázku, geometrii, materiály, standardní export a balíček pro EasyPrint. Kontrola syntaxe všech 11 skriptů v `web/` a souboru `offline.js` i kontrola závislostí `pip check` prošly.
- **Lokální server:** HTTP test ověřil vestavěný obrázek a vlastní PNG s vyhlazováním. U obou 3MF zkontroloval archiv, rozměry a počet komponent. Automatizovaný průchod v Chromu zahrnoval i ukončení aplikace tlačítkem v prohlížeči.
- **Oba režimy v Chromu:** ověřeno označení v1.2 v záhlaví a v českém i anglickém přehledu novinek. Načtení ukázky, přepnutí na originál a zpět, změna šířky, ruční obnova náhledu, import dvoubarevného PNG, uložení a otevření projektu, stažení PNG a 3MF. Exportovaný model měl šířku 60 mm a dvě komponenty. PrusaSlicer při načtení lokálního exportu přes `--info` uvedl rozměry 60 × 47,14 × 1 mm.
- **Aktualizace a offline režim:** na místním statickém serveru pod cestou `/Color2Mesh/` proběhl přechod z 1.23.0 na 1.24.0. Volba **Později** zachovala náhled, projekt šel uložit a po obnovení načíst. Při zkoušce dvou karet se po aktivaci prázdné karty načetlo nové sestavení. Karta se simulovanou rozpracovanou prací používala původní sestavení včetně převodního jádra. Po odpojení sítě v Chromu a obnovení stránky fungoval převod i export.
- **Projekty:** zkušební archivy se společnými poli a verzemi 1–8 se načetly se shodným nastavením a paletou. Ukládání dál používá formát 8.
- **Rozsah:** vizuální kontrolu již provedl uživatel. Benchmark barevných algoritmů byl ze zadání vynechán. Přímé odeslání na Printables, živý import v EasyPrint, spuštění PrusaSliceru přes webový odkaz, fyzický tisk a veřejné nasazení nebyly součástí tohoto ověření.

## v1.1 – Image Editing & Geometry · interní sestavení 1.20.0

- **Regrese:** všech 67 testů `unittest discover -s tests` prošlo. Místní HTTP test ověřil ukázku i import PNG s vyhlazováním a vytvořil dvě platná 3MF. Kontrola syntaxe všech deseti skriptů včetně `offline.js` a kontrola závislostí `pip check` prošly. Kontrola odkazů na 200 jedinečných ID, dvojic českých a anglických překladů a shody parametrů textů prošla.
- **Chrome a Edge v dočasných profilech:** automatizované ovládání lokální aplikace v obou prohlížečích a statického webu v Chromu na místní adrese včetně cesty `/Color2Mesh/`. Ukázka, vlastní obrázek, originál a výsledek, výřez, obě osy překlopení, společné i různé poloměry, obrys z alfa kanálu, filtr plochy, největší objekt, vyplnění a zachování otvoru, odsazení, vyhlazení, rámeček a ručně přidané barvy. Opětovné načtení uloženého projektu v obou režimech obnovilo shodný náhled. Kontrola českého i anglického přehledu změn, motivů, titulku sliceru a stažení PNG a 3MF. V místní verzi navíc jednotlivé pixely, ruční obarvení oblasti, vrácení úprav, klávesnicový ořez a ukončení.
- **Offline:** po prvním převodu a odpojení sítě se statická aplikace znovu načetla z mezipaměti sestavení 1.20.0. Otevřela uložený projekt, zobrazila novinky a stáhla lokální 3MF. Dialog předání reagoval na odpojení i návrat připojení. Ověřen také náhradní postup při chybě odeslání. Při simulaci aktualizace z mezipaměti označené 1.19.1 se po zavření původní stránky aktivovalo sestavení 1.20.0. Stará mezipaměť zmizela a nesouvisející záznam zůstal uložený.
- **Projekty:** vstup se společnými poli starších formátů a čísly verzí 1–8 se načetl se shodným výsledkem. Po uložení do formátu 8 a novém otevření zůstaly zachované zdrojové bajty i náhled. Samostatné testy ověřily výřez, obrys, rohy, paletu, filamenty, ruční úpravy a odmítnutí poškozených i nepodporovaných archivů.
- **3MF:** shoda PNG s vloženým náhledem a shoda vrcholů standardní a předávací varianty. Kombinovaný model měl 10 984 trojúhelníků a čtyři použité materiály. Standardní sestava měla čtyři sítě. Soubor pro EasyPrint měl jednu síť a čtyři pojmenované objemy. Regresní test s 95 oddělenými částmi zkontroloval seskupení, HEX, názvy, logické nástroje a rozsahy trojúhelníků. Testy geometrie pokryly orientaci, uzavřenost, degenerované trojúhelníky, rozměry a objemy.
- **PrusaSlicer:** skutečný automatizovaný import obou souborů a opětovné uložení přes konzolové rozhraní zachovaly čtyři objemy. U předávací varianty se zachovala čísla extruderů 1–4. U modelu s 95 oddělenými částmi zůstaly při stejném importu čtyři pojmenované objemy s odpovídajícími HEX odstíny. Nástroje 1–4 zachovala varianta pro EasyPrint. Standardní 3MF ponechává přiřazení nástrojů na uživateli.
- **Hranice ověření:** odpověď služby Printables byla simulovaná v prohlížeči. Neproběhlo nahrání na produkční EasyPrint, spuštění přes protokol PrusaSliceru, ruční testování sliceru ani ruční průchod prohlížečem, fyzický tisk nebo kontrola veřejného nasazení. GitHub Release a GitHub Pages z tohoto sestavení nebyly publikovány.

## Veřejná verze 1 · sestavení 1.14.0

- Prošlo 33 automatických testů, kontrola syntaxe JavaScriptu a `pip check`.
- Chrome ověřil rozměry tří poměrů stran, výchozí párování, změnu počtu barev, obnovu projektu, dialog ovládaný klávesnicí a oba jazyky v šířce 320 px. Po vypnutí testovacího serveru a zablokování CDN se načetla ukázka a vyexportoval se sedmidílný 3MF o rozměrech 200 × 200 × 1 mm.
- Lokální server odmítl požadavek bez tokenu a neplatný formát JSON. Ověřeny byly ochranné hlavičky, výpočet náhledu a export 3MF.
- Ve verzovaných souborech a historii se kontrolovaly běžné vzory přihlašovacích údajů. Kontrola je nenašla. Ze souborů obrázků je ve větvi `main` logo a horská ukázka. Historie obsahuje i dřívější formát dodaného loga.
- Ověřil se otisk přibaleného balíčku Pillow. OSV nehlásilo problémy u ověřených verzí NumPy, SciPy a Shapely. Pro Pillow 13.0.0 uvedlo hlášení k operacím `ImageMath`, které převodní kód nepoužívá. [Hlášení k ImageMath](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)

## Veřejná verze 1 · sestavení 1.11.0

- Prošlo 31 automatických testů a kontrola syntaxe JavaScriptu.
- V Chromu prošlo spárování s Panchroma PLA, detekce tří barev Snapmaker PETG a započtení samostatné barvy rámečku jako čtvrtého filamentu.
- Rámeček se obnovil z projektu `.c2m` se stejnou barvou, nastavenou šířkou a náhledem. Export zachoval vnější rozměry a obsahoval názvy dílů s názvem odstínu a hodnotou HEX. OrcaSlicer ohlásil `manifold = yes`.
- Přibalený katalog obsahuje 2 462 záznamů. Ověřeno PETG u všech jedenácti dosavadních výrobců a 200 variant Panchroma PLA.
- Soubor loga je bitově shodný s dodaným obrázkem. Snímky pro Printables jsou z vestavěné ukázky a připravené v pracovních podkladech.
- Finální Windows EXE načetlo nové logo a prošlo kontrolou lokálního API a zkušebním exportem 3MF.

## Veřejná verze 1 · sestavení 1.10.2

| Oblast | Výsledek |
| --- | --- |
| Automatické testy a syntaxe JavaScriptu | 30 testů prošlo. Pokrývají geometrii, starší projekty, katalog, povolené obrazové formáty, platné XML v metadatech 3MF a webové soubory pod cestou repozitáře. |
| Chrome na Windows | Prošla čeština a angličtina, šířka 320 px, ovládání dialogu klávesnicí, katalog a párování, lokální pixelové korekce s ruční aktualizací, výběr a slučování oblastí a opětovné otevření projektů v lokální i webové verzi. Výstupní tlačítka jsou dostupná i ve vyšším souhrnu modelu. |
| Edge na Windows | Prošlo první načtení webové aplikace včetně přibaleného Pillow a vytvoření náhledu. |
| Web offline | Po prvním převodu se aplikace znovu načetla s vypnutým testovacím serverem a zablokovanými požadavky na CDN. Z vestavěné ukázky vytvořila náhled a vyexportovala 3MF. |
| 3MF a slicer | OrcaSlicer označil ukázkový, pixelově upravený i sloučený model za uzavřené sítě (`manifold = yes`). Projekty obnovené v lokální a webové verzi daly stejný náhled a stejné XML modelu. Fyzický zkušební výtisk není součástí ověření. |
| Windows EXE | Izolované sestavení přes PyInstaller 6.22.3 a Python 3.14.0 nastartovalo lokální server a přes API vyexportovalo 3MF s vyhlazenými obrysy. |
| Lokální API a repozitář | Ověřeno odmítnutí požadavku bez tokenu a neplatného typu JSON. Kontrola verzovaných cest a běžných vzorů přihlašovacích údajů v historii nenašla odpovídající položky. |

### Bezpečnost závislostí

Kontrola uváděných problémů ve zdrojích PyPI a OSV pokryla NumPy, SciPy, Pillow a Shapely v ověřeném prostředí Windows a ve webovém workeru. Odpovídající verze NumPy, SciPy a Shapely neměly v odečtených datech hlášení. Web místo Pillow 12.2.0 z původní distribuce používá kompatibilní sestavení 13.0.0 od Pyodide s ověřeným SHA-256. Windows vyžadují Pillow 13. U Pillow 13.0.0 bylo uvedeno hlášení pro `ImageMath`, které Color2Mesh při zpracování obrázků nepoužívá. [Pillow pro Pyodide](https://anaconda.org/pyodide/pillow) · [Hlášení k ImageMath](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)

Kontroly na počítači odpovídají statické cestě projektu a lokálnímu serveru. Po nasazení na GitHub Pages zopakujte zkoušku na veřejné HTTPS adrese. [Postup zveřejnění](PUBLISHING.md)

## Původní verze 1.0

- 7 automatických skupin testů: **PASS** (včetně desítek náhodných rastrů pro 2–9 barev, podkladu ze stávající i nové barvy, celé probarvené tloušťky, otvorů, sloučení cílových barev, orientace a rozměrů).
- End-to-end přes lokální HTTP API (demo 300 × 225 × 2,4 mm): **PASS**; šest materiálových dílů (pět barev + nový podklad).
- End-to-end přes lokální HTTP API (pětibarevný rodinný portrét 300 × 300 × 2,4 mm): **PASS**; pět dílů včetně sloučeného podkladu.
- Oba vygenerované 3MF soubory byly otevřeny pomocí lib3mf. 0 varování; každý díl uzavřený, orientovaný a validní.
- JavaScript prošel kontrolou syntaxe.
- Grafické klikací testy se nepodařilo spustit: v testovacím prostředí není dostupná funkční binárka Chromium. Je nutné otestovat rozhraní v běžném prohlížeči na Windows.
- Testované jádro na Linuxu použilo GEOS C API. Na Windows je výchozí Shapely 2.1 s GEOS, tuto větev a Windows spouštěcí soubory je potřeba ověřit na Windows.
- Konkrétní tiskový profil a import v Bambu Studio / OrcaSlicer zde nebyly ověřeny.
