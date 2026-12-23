# Výsledky ověření Color2Mesh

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
