# Color2Mesh – pravidla pro další vývoj

Color2Mesh převádí obrázky s typicky 2–9 barvami na vícebarevný 3MF pro FDM tisk. Funguje s lokálním serverem na Windows i jako statická webová aplikace. Příkazy spouštějte ze složky `Color2Mesh`, kde je `app.py`. Uživatelský postup je česky v `README.cs.md` a anglicky v `README.md`. Výsledky původního ověření verze 1.0 jsou v `TEST_RESULTS.md`.

## Způsob práce a úspora kontextu

- Podrobné zadání uživatele zachovejte v plném rozsahu. Úspora prostředků nesmí vést k vynechání požadavků, bezpečnostních kontrol ani potřebných testů.
- Na začátku ověřte aktuální větev, stav pracovního stromu a relevantní změny. Následující přehled architektury je orientační; skutečný aktuální kód má přednost. Nevracejte uživatelské změny.
- Vyhledávejte konkrétní symboly a jejich volající, čtěte relevantní úseky souborů a rozšiřujte analýzu podle zjištěných závislostí. Neprovádějte plošný audit ani nesouvisející refaktoring.
- Bez konkrétního důvodu neprocházejte `.git`, `.venv`, `node_modules`, cache, sestavení, binární soubory, exporty, rozsáhlé katalogy ani `Color2Mesh_Benchmark/`. Benchmark používejte jen na výslovný požadavek nebo je-li nezbytný pro zadané měření. Referenční data neměňte a nepublikujte.
- Využívejte existující funkce, testovací přípravky a společné jádro. Nevytvářejte duplicitní implementace pro server a web. Nevypisujte celé velké soubory ani úspěšné testovací logy; při chybě načtěte relevantní diagnostiku.
- Po implementaci kontrolujte především vlastní diff a přímo dotčené závislosti. Dokumentaci aktualizujte cíleně, nikoli plošným přepisováním.
- Pokud opakované pokusy nevedou k řešení, změňte postup na základě diagnostiky; při zásadním nejasném požadavku nebo externím omezení informujte uživatele. Nevydávejte neověřené chování za funkční.
- Závěrečný souhrn: změny, skutečně provedené testy a jejich výsledky, neprovedené kontroly a důvody, známá omezení a návrh názvu commitu. Nevypisujte celý změněný kód.

## Architektura a tok dat

| Soubor | Odpovědnost |
| --- | --- |
| `app.py` | Lokální HTTP server na `127.0.0.1`, statické soubory a JSON/binární API. Ověřuje hlavičku Host a u požadavků POST token vložený do HTML. Přístup k API je uvnitř společného zámku. |
| `conversion.py` | Společné převodní operace serveru a webového workeru. Zdrojové obrázky a výsledky náhledu drží v oddělených paměťových úložištích, každé má kapacitu tří položek. |
| `palette.py` | Načítá obrázky přes Pillow, aplikuje orientaci EXIF a zpracovává průhlednost podle zvoleného režimu; při automatickém obrysu musí zůstat dostupný alfa kanál. Rozpoznává paletu, přiřazuje pixely podle vzdálenosti v prostoru Lab, aplikuje cílové barvy, čistí malé čtyřsouvislé oblasti, aplikuje ruční přebarvení a opravuje diagonální dotyky voláním `geometry.resolve_corners`. Vrací rastr indexů materiálů, barvy, ověřená nastavení, PNG a statistiky. |
| `filaments.py`, `color_distance.py` | Operace `/api/filaments` v obou režimech. Řadí podle CIEDE2000, přiřazuje různé HEX skupinám materiálů a vybírá dostupné odstíny pro novou redukci. |
| `web/filament-catalog.js`, `web/filament-ui.js`, `web/data/` | Normalizace veřejných dat Open Filament Database, přibalený katalog s licencí MIT a rozhraní knihovny filamentů. Uživatelská data jsou v prohlížeči. Přibalený katalog aktualizuje `tools/import-filaments.cjs`. |
| `offline.js`, `web/updates.js` | Statický web připraví celé sestavení do samostatné cache. Při změně publikovaných souborů zvyšte číslo sestavení včetně workeru a zkontrolujte seznam `appFiles`. Před obnovením ověřte rozpracovanou práci v každé kartě. Verzované knihovny sdílejte pouze pro shodné adresy. Lokální server a EXE mají vlastní token. |
| `project.py` | Verzovaný formát `.c2m` a validace souborů projektu. Archiv obsahuje `project.json` a původní data obrázku v `source-image`. |
| `geometry.py` | Z materiálového rastru sestaví obrysy s otvory, trianguluje je pomocí Shapely 2.1+ a GEOS, vytvoří uzavřenou síť každého materiálu a zapíše 3MF Core. Obsahuje i náhradní triangulaci přes GEOS C API pro Linux. |
| `index.html`, `web/style.css`, `web/workspace.js`, `web/client.js`, `web/i18n.js` | České a anglické rozhraní sdílené webovou a lokální verzí. Klient spravuje vstup, paletu, rozměry, náhled a stahování. Modul `web/workspace.js` spravuje šest sekcí a jejich souhrny. Uložené palety jsou součástí sekce Paleta barev. Rozbalení sekce nesmí spouštět převod. Jazyk, motiv, otevřené sekce a vlastní palety ukládá klient do `localStorage` pro danou adresu a port. |
| `messages.py` | Stabilní kódy chyb pro oba režimy. API dál poskytuje textovou chybu a uživatelské rozhraní podle kódu použije překlad z `web/i18n.js`. |
| `web/browser-worker.js`, `web/browser-api.py` | Webová verze načítá Pyodide ve workeru a předává převody společným operacím. GitHub Pages je připravené na publikaci z `main / (root)`. |
| `tests/test_core.py`, `tests/api_smoke.py` | Testy jádra přes `unittest` a integrační ověření přes spuštěný HTTP server. |
| `Spustit_Color2Mesh.cmd`, `Vytvorit_EXE.cmd` | Spuštění na Windows s existujícím nebo novým `.venv` a volitelné sestavení přes PyInstaller. Závislosti aplikace jsou v `requirements.txt`. |

`/api/upload` nebo `/api/demo` vytvoří zdroj a vrátí jeho ID. `/api/palette` znovu detekuje paletu pro dané ID zdroje. `/api/preview` přijme ID zdroje, dvojici palet a nastavení. Uloží zpracovaný rastr a vrátí ID náhledu. `/api/export` z tohoto náhledu vrací PNG nebo vytvoří 3MF. Klient po změně vstupů čeká na aktuální náhled a pomocí revize ignoruje zastaralé odpovědi.

Ruční přebarvení používá v `/api/preview` volitelné `regionEdits` a `paint`. Server převede kliknutí z normalizovaných souřadnic výsledného náhledu do rastru před opravou rohů. Klient drží v relaci pořadí zásahů s normalizovaným bodem, očekávaným a cílovým filamentem a režimem. Při přepočtu server přeskočí zásahy, jejichž očekávaný nebo cílový filament už neodpovídá.

`/api/pixel-preview` vrací pracovní rastr před opravou rohů a vyhlazením. U pixelového zásahu se ukládají rozměry mřížky a původní filament. Klient zobrazuje rozpracované pixelové úpravy na plátně a zpracuje je jedním požadavkem na ruční aktualizaci náhledu. Projekt zahrnuje i čekající zásahy, export PNG a 3MF vyžaduje aktuální náhled. `autoPitch` odvozuje cílovou velikost pixelu z `nozzle`. Volitelný `style` ovlivňuje přípravu oblastí před čištěním ostrůvků a ručními zásahy.

`/api/select-regions` vybere nebo odebere jednu souvislou oblast v aktuálním náhledu a vrátí průhlednou vrstvu zvýraznění. Sloučení pracuje s komponentami před přebarvením a tvoří jeden zásah v historii. Projekt ukládá provedená sloučení, výběr před potvrzením patří k aktuálnímu náhledu.

`/api/save-project` ukládá zdrojový obrázek a nastavení projektu do jednoho souboru. `/api/open-project` ověří soubor, znovu vytvoří náhled ze zdroje a přidělí nové identifikátory. Jazyk a motiv patří k místnímu nastavení aplikace.

## Co zachovat

- Úpravy dělejte v příslušné vrstvě a v rozsahu konkrétního požadavku. Zachovejte výchozí hodnoty, stávající pracovní postup a vzhled včetně světlého a tmavého motivu. Uživatelské rozhraní a návody udržujte v obou jazykových verzích a textové soubory v UTF-8.
- Git operace měnící stav (commit, push, merge, tag, změna větve, reset, stash) provádí uživatel prostřednictvím GitHub Desktop, pokud výslovně nepožádá jinak. Používejte pouze čtecí kontroly Gitu a navrhněte anglický název commitu (`feat:`, `fix:`, `docs:` apod.).
- Zachovejte existující interní číslování sestavení a aktualizujte související údaje konzistentně podle aktuálního kódu (zejména `VERSION`, `data-build`, verze webové mezipaměti). Stabilní označení je `v1.3` (Color Processing 2.0), interní sestavení `1.30.0`. Další stabilní verzi připravte pouze na pokyn uživatele. Verze projektu `.c2m` je samostatná.
- U každé relevantní změny aktualizujte `CHANGELOG.md`, dotčenou českou a anglickou dokumentaci a u nových funkcí a významných vylepšení také Co je nového / What's New v obou jazycích. Opravy chyb zaznamenávejte v `CHANGELOG.md` a vynechte je z přehledu nových funkcí. Historické záznamy a tagy nepřepisujte.
- V obou režimech zpracovávejte obrázky na zařízení uživatele a zachovejte kontrolu Host a tokenu pro lokální HTTP server. Dodržujte omezení vstupu 35 MB a 40 Mpx, limit 1400 px na delší straně před opravou rohů a limit milionu hran mezi materiály. Změnu limitů odůvodněte měřením nebo konkrétním požadavkem.
- Zdrojová barva určuje přiřazení pixelů a cílová barva představuje filament. Stejné cílové barvy sdílejí jeden materiál. Automatická detekce a zpracování podporují i jednobarevný vstup. V rozhraní se podklad volí výhradně z cílové palety. Při otevření starého projektu se vlastní odstín převede na nejbližší barvu palety. Jádro dál umí zpracovat samostatný podklad ve starších datech. Plná hloubka probarvení znamená model bez podkladu.
- Detekce i přizpůsobení obrázku používají společný ovladač počtu barev a tlačítko Použít obarvení. Volba zachování oblastí páruje právě zobrazenou paletu. Rámeček používá cílovou paletu a při načtení staršího projektu se vlastní odstín převede na nejbližší barvu. Prohlížeč načítá pouze přibalený katalog. Veřejný zdroj stahuje správce pomocí importního nástroje.
- Metoda detekce určuje výběr odstínů ze zdrojového obrázku v automatickém režimu. Chybějící metoda ve starých požadavcích a projektech znamená Vyvážená. Volba metody a styl zpracování obrysů jsou samostatná nastavení.
- Prosté párování zachovává zdrojovou paletu a přepisuje odpovídající cílové HEX v ručních zásazích. Přizpůsobení obrázku vytváří novou zdrojovou paletu a ukládá předchozí úpravy pro obnovení. Zámky patří k řádkům palety a ukládají se v projektu. Uživatelskou knihovnu, pojmenované sady a osobní exporty nepřidávejte do Gitu.
- Náhled, statistiky materiálů a 3MF odvozujte ze stejného zpracovaného stavu. Export pracuje s rastrem, který může být po opravě diagonálních dotyků jemnější než PNG. Chování zachovejte i při rychlé změně nastavení.
- Při změnách geometrie zachovejte otvory, společná rozhraní materiálů, přesné rozměry v milimetrech a orientaci bez nechtěného zrcadlení; výslovně zvolené překlopení respektujte. Síť každého dílu musí být uzavřená, se souhlasnou orientací ploch a bez degenerovaných trojúhelníků. Ověřujte objem jednotlivých materiálů i celého modelu. Standardní export má jednu sestavu s pojmenovanými materiálovými díly. Zachovejte funkční kompatibilitu EasyPrint a jeho přiřazení barev; případnou specifickou exportní variantu oddělte od standardního exportu.

## Plán vývoje

- **v1.1 – Image Editing & Geometry.** Předchozí verze. Ořez ukládejte v souřadnicích celého zdroje. Překlopení respektuje výřez, ruční historii a alfa kanál. Poloměry zůstávají na rozích modelu. Obdélník, zaoblený obdélník a obrys z průhlednosti používají stejný postup od náhledu po export. Ruční barvy se zapojí do přiřazení pixelů až po výslovné volbě uživatele. U formátu 8 testujte také načítání starších projektů.
- **v1.2 – User Interface & Workflow.** Předchozí verze. Hlavní lišta sdružuje soubory a export. Ořez a obě překlopení patří k náhledu. Ruční přebarvení používá výběr `paintTarget` u náhledu. Vzorky barev se odvozují z jeho možností. Stav sekcí patří k místním předvolbám prohlížeče.
- **v1.3 – Color Processing 2.0.** Stabilní verze `v1.3`, interní sestavení `1.30.0`. Při změnách geometrie náhled vždy přebírá celou paletu. Nová detekce patří k načtení obrázku, potvrzení interaktivního ořezu automatické palety a výslovnému obarvení. Etapa A používá K10 pro výběr odstínů. V etapě B platí volby akcentů a šumu pouze pro Výrazné barvy. V projektu oddělujte čekající a použité hodnoty. Zachovejte původní rozhodnutí o počtu Auto. Etapa C1 používá K10 i u aktivních obrysů: histogram a sousednosti smějí zahrnovat pouze potvrzené pixely motivu. Zachovejte přesné barvy, stávající geometrii a export. Etapa C2 využívá zámky zdrojové palety jako pevné kotvy automatické detekce; volné odstíny optimalizujte ve zbývajících slotech. C2 bez priorit používala nezměněné K10. Etapa C3 při pěti a více odstínech v metodách Fotografie a Výrazné barvy vyhodnocuje lokálně kontrastní souvislé detaily. Pro Výrazné barvy respektuje sílu ochrany (vypnuto znamená C2); nepřidává barvy, nemění Auto rozhodnutí, explicitní zámky, přiřazení pixelů ani formát projektu. Každou alternativu porovnává s K10 a kontroluje globální i lokální chybu. Ruční geometrické barvy nezahrnujte do přiřazení pixelů bez výslovného použití obarvení. Změny algoritmů oddělte od úprav uživatelského rozhraní.
- Při kontrole starších referencí rozlišujte podporu obrysů (C1), pevné priority (C2) a ochranu detailů (C3). Přehled ověření je v `TEST_RESULTS.md`. Poznámky k vydání jsou v `RELEASE_NOTES_v1.3.md`.
- Vlastní masky SVG/PNG a pokročilé rámečky jsou pouze náměty bez přiřazené verze a termínu. Plán neopravňuje k automatické implementaci. Pracujte pouze na aktuálním zadání.


## Rozsah ověřování

| Změna | Výchozí rozsah |
| --- | --- |
| Text, ikona, CSS | Kontrola dotčeného rozhraní, lokalizace a syntaxe změněných souborů. |
| Nová funkce nebo oprava | Cílené automatizované testy nové funkce a přímo související regresní testy. |
| Sdílené API, projekt, geometrie, export | Rozšířené testy dotčeného jádra a integračních cest; ověřte relevantní režimy a kompatibilitu. |
| Barevné algoritmy nebo výkon | Cílené testy a srovnávací měření podle zadání; plný benchmark pouze podle potřeby. |
| Veřejné vydání | Kompletní regresní sada, integrační a ruční kontroly v obou režimech. |

- Výslovné požadavky na testy v aktuálním zadání mají přednost před výchozím rozsahem. Kompletní sadu spusťte také tehdy, když rozsah zásahu nebo riziko regrese nelze spolehlivě omezit.
- Nejprve spusťte rychlé cílené kontroly, opravte chyby a poté proveďte potřebné širší ověření. Neopakujte nezměněné úspěšné kontroly bez důvodu.
- Pro cílené testy použijte konkrétní testovací třídu/metodu přes `unittest` nebo filtr `-k`, podle skutečných názvů testů. Při změně JavaScriptu kontrolujte dotčené soubory.
- Při změně geometrie ověřte uzavřenost sítí, rozměry, objemy, otvory, orientaci a nepřekrývání materiálů v relevantních případech. Při změně exportu ověřte i strukturu 3MF a přiřazení barev. Import ve sliceru nebo EasyPrint uvádějte jako ověřený pouze po skutečném importu.
- Není-li dostupný prohlížeč, slicer nebo jiný potřebný nástroj, uveďte neprovedenou kontrolu v závěru. Automatizovaný test nenahrazuje neprovedenou ruční kontrolu.

## Ověření na Windows

Použijte existující `.venv`. Následující příkazy jsou referenční postup pro kompletní ověření; při běžné změně vyberte kontroly podle předchozí kapitoly. Test jádra ani kontrola syntaxe JavaScriptu nepotřebují běžící server.

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests
node --check web\client.js
node --check web\i18n.js
node --check web\browser-worker.js
```

Spusťte testovací server v samostatném terminálu. Pokud je port obsazený, zvolte jiný nebo použijte `--port 0` a převezměte adresu z výpisu.

```powershell
.\.venv\Scripts\python.exe -B app.py --port 8788 --no-browser
```

Z druhého terminálu spusťte integrační test. Bez `--image` použije vestavěnou ukázku, s touto volbou ověří nahrání vlastního obrázku. Volba `--smooth` zapne vyhlazování a `--save` uloží výsledný 3MF pro kontrolu ve sliceru.

```powershell
.\.venv\Scripts\python.exe -B tests\api_smoke.py --url http://127.0.0.1:8788/
```

Při kompletním ověření rozhraní ověřte načtení ukázky i souboru, aktualizaci náhledu, přepnutí originálu, stažení PNG a 3MF a ukončení aplikace v prohlížeči. Po změně převodu pokryjte dotčené okrajové případy včetně podkladu, otvorů, diagonálních dotyků nebo orientace. Testovací server ukončete po dokončení kontroly.
