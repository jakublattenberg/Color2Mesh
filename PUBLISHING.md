# Publikování na GitHub Pages

## Vývojové sestavení v1.2-dev

Ve větvi `develop/v1.2` se připravuje dokončení rozhraní a aktualizace webu (interní sestavení `1.23.0`). Při místním ověření porovnejte číslo v `conversion.py`, v atributu `data-build` a ve verzi mezipaměti v `offline.js`. Ověřte dostupnost `web/workspace.js` a `web/updates.js` i jejich zařazení do offline mezipaměti. Ikony jsou vložené přímo do `index.html`. Přiložte i soubor `web/data/LUCIDE-LICENSE.txt`. Projektový formát zůstává 8.

### Kontrola aktualizací před zveřejněním

Vždy nasaďte i `offline.js` a `web/updates.js`. Na statickém serveru zkontrolujte, že všechny cesty v `appFiles` vracejí stav 200. Worker ověřuje číslo sestavení v HTML i převodním jádru. Neúplný balíček odmítne. Pro každý změněný balíček použijte nové číslo sestavení.

Při zkoušce ponechte v jedné kartě rozpracovaný obrázek. V druhé otevřete prázdnou aplikaci, nahraďte soubory novým sestavením na stejné adrese a ověřte, že se obnovila jen prázdná karta. V kartě s obrázkem vyberte **Později**, uložte projekt a ověřte aktualizaci po novém otevření. Potom aplikaci načtěte bez připojení. Při prvním přechodu z původního workeru může být nutné po uložení projektu jednou obnovit stránku.

## Stabilní verze v1.1

V rozhraní je stabilní verze **Color2Mesh v1.1**. Interní sestavení `1.20.0` používají převodní jádro, atribut `data-build` a mezipaměť v `offline.js`. Formát projektů `.c2m` má samostatnou verzi 8. Anglický text pro GitHub Release je v [poznámkách k v1.1](RELEASE_NOTES_v1.1.md).

- Kód Color2Mesh je dostupný pod [licencí MIT](LICENSE). Podmínky přibaleného katalogu a Pillow platí samostatně.
- Pro náhledy v GitHub repozitáři použijte vestavěný ukázkový obrázek. Vhodný je snímek náhledu s výsledným modelem a druhý snímek s výběrem skutečných filamentů. Logo je v [`web/color2mesh-logo.png`](web/color2mesh-logo.png).
- Do popisu lze použít tento anglický text.

  > Convert illustrations and flat artwork into multicolor 3MF models for 3D printing. Match colors to real filaments, fine-tune regions or individual pixels, and save an editable project. Image conversion runs locally in the browser.

### Logo

Používá se dodaný obrázek s tyrkysovou ikonou a oranžovým blokem 3MF. Z něj vycházejí barvy tlačítek i značky.

### Přibalený balíček pro web

Stabilní Pyodide 314.0.8 dodává Pillow 12.2. Color2Mesh používá místo něj oficiální Pillow 13.0.0 pro `cp314` a ABI `pyemscripten_2026_0`. Zkontrolovaný SHA-256 je `525cd264da2a0612b969d131b01eb9ca4c679fc47e8004aa34247a4df078775d`. Licence je v metadatech původního balíčku. Při aktualizaci ověřte ABI, otisk, bezpečnostní hlášení a převod ve webovém workeru. [Oficiální balíček Pyodide](https://anaconda.org/pyodide/pillow) · [Kompatibilita ABI](https://pyodide.org/en/stable/development/abi.html)

## Místní ověření webové verze

Web používá stejné převodní jádro jako verze pro Windows. Python běží ve webovém workeru přes Pyodide. Z CDN se stahuje pevně určená verze běhového prostředí a potřebné knihovny. Vstupní obrázky, náhledy a 3MF se zpracovávají v zařízení uživatele. [Dokumentace webových workerů v Pyodide](https://pyodide.org/en/314.0.8/usage/webworker.html)

V kořeni projektu spusťte místní statický server.

```powershell
.\.venv\Scripts\python.exe -B -m http.server 8788 --bind 127.0.0.1
```

Otevřete [místní webovou verzi](http://127.0.0.1:8788/). Vyzkoušejte vestavěný obrázek, vlastní soubor a stažení PNG a 3MF. První převod načte knihovny z internetu a service worker je uloží pro další práci bez připojení. Při každém vydání aktualizujte verzi mezipaměti v `offline.js`.

Pro kontrolu projektové adresy použijte export verzovaných souborů do dočasné složky `Color2Mesh`. Statický server spusťte nad touto složkou a otevřete cestu `/Color2Mesh/`. Po prvním převodu obnovte stránku bez internetu a ověřte, že znovu vytvoří náhled i 3MF.

Pro tuto stabilní verzi ověřte, že se v záhlaví i v přehledu novinek zobrazuje v1.1, nadpis dialogu sliceru obsahuje jen lokalizovaný název a mezipaměť končí na `1.20.0`. Zkontrolujte cesty i z podadresáře. Při ověřování aktualizace použijte dvě místní sestavení a stejný port i cestu. Zvyšte verzi včetně `offline.js` při každé změně publikovaných souborů. Nasazujte celé sestavení společně. Na GitHub Pages ponechte relativní cesty.

## Obsah veřejného repozitáře

Přehled verzovaných cest vypíše `git ls-tree -r --name-only HEAD`. Patří sem zdrojový kód, dokumentace, testy, skripty pro Windows, přibalený katalog s licencí, knihovna Pillow, logo a vestavěná ukázka. Osobní fotografie, soubory projektů, modely, zálohy filamentů, virtuální prostředí a přihlašovací údaje patří mimo repozitář.

## Nastavení GitHub Pages

1. V repozitáři na GitHubu vyberte **Settings → Pages → Deploy from a branch → main → / (root)**. GitHub Pages použije `index.html` z kořene repozitáře. Soubor `.nojekyll` zajišťuje obsluhu statických souborů přímo z větve. Po aktivaci se další změny nahrané do `main` nasazují automaticky. Adresu uvidíte v nastavení Pages, u projektového webu obvykle ve tvaru `https://<vlastník>.github.io/<repozitář>/`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Statické soubory a .nojekyll](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site#static-site-generators)
   Po nasazení zopakujte rychlý převod a stažení 3MF z veřejné HTTPS adresy.

## Trvalé ověření vlastnictví na Printables

V části **Metoda ověření** vyberte **Meta tag**. Stránka projektu žije pod cestou `/Color2Mesh/`. Soubor pod `/.well-known/` by musel být v kořeni domény. Ověřovací značku `printables:app` ponechte trvale přímo v hlavičce souboru `index.html`. Printables ji i po schválení kontroluje každý den.

Po nasazení spusťte v PowerShellu následující kontrolu. Používá požadavek bez přihlášení a odmítne přesměrování.

```powershell
$url = 'https://jakublattenberg.github.io/Color2Mesh/'
$page = Invoke-WebRequest -UseBasicParsing -Uri $url -MaximumRedirection 0 -ErrorAction Stop
$proof = '<meta name="printables:app" content="https://www.printables.com/app/XRVOKZd">'
if ($page.StatusCode -eq 200 -and ($page.Content -split '</head>', 2)[0].Contains($proof)) {
    'OK - Printables'
} else {
    'Overovaci znacka zatim chybi'
}
```

Po úspěšné kontrole klikněte na **Ověřit**.
