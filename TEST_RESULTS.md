# Výsledky ověření Color2Mesh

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
