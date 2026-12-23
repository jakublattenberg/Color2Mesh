# Ověření verze 1.0

- 7 automatických skupin testů: **PASS** (včetně desítek náhodných rastrů pro 2–9 barev, podkladu ze stávající i nové barvy, celé probarvené tloušťky, otvorů, sloučení cílových barev, orientace a rozměrů).
- End-to-end přes lokální HTTP API (demo 300 × 225 × 2,4 mm): **PASS**; šest materiálových dílů (pět barev + nový podklad).
- End-to-end přes lokální HTTP API (pětibarevný rodinný portrét 300 × 300 × 2,4 mm): **PASS**; pět dílů včetně sloučeného podkladu.
- Oba vygenerované 3MF soubory byly otevřeny pomocí lib3mf. 0 varování; každý díl uzavřený, orientovaný a validní.
- JavaScript prošel kontrolou syntaxe.
- Grafické klikací testy se nepodařilo spustit: v testovacím prostředí není dostupná funkční binárka Chromium. Je nutné otestovat rozhraní v běžném prohlížeči na Windows.
- Testované jádro na Linuxu použilo GEOS C API. Na Windows je výchozí Shapely 2.1 s GEOS, tuto větev a Windows spouštěcí soubory je potřeba ověřit na Windows.
- Konkrétní tiskový profil a import v Bambu Studio / OrcaSlicer zde nebyly ověřeny.
