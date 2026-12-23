# GitHub Pages a Printables Apps

## Místní ověření webové verze

Web používá stejné převodní jádro jako verze pro Windows. Python běží ve webovém workeru přes Pyodide. Z CDN se stahuje pevně určená verze běhového prostředí a potřebné knihovny. Vstupní obrázky, náhledy a 3MF se zpracovávají v zařízení uživatele. [Dokumentace webových workerů v Pyodide](https://pyodide.org/en/314.0.8/usage/webworker.html)

V kořeni projektu spusťte místní statický server.

```powershell
.\.venv\Scripts\python.exe -B -m http.server 8788 --bind 127.0.0.1
```

Otevřete [místní webovou verzi](http://127.0.0.1:8788/). Vyzkoušejte vestavěný obrázek, vlastní soubor a stažení PNG a 3MF. První převod načte knihovny z internetu a service worker je uloží pro další práci bez připojení. Při každém vydání aktualizujte verzi mezipaměti v `offline.js`.

## Až bude schválené zveřejnění

1. V repozitáři na GitHubu vyberte **Settings → Pages → Deploy from a branch → main → / (root)**. GitHub Pages použije `index.html` z kořene repozitáře. Soubor `.nojekyll` zajišťuje obsluhu statických souborů přímo z větve. Po aktivaci se další změny nahrané do `main` nasazují automaticky. Adresu uvidíte v nastavení Pages, u projektového webu obvykle ve tvaru `https://<vlastník>.github.io/<repozitář>/`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site) · [Statické soubory a .nojekyll](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site#static-site-generators)
2. Na Printables použijte **Add app**. Vyplňte název, adresu funkční webové aplikace, popis, kategorii a cenu. Přidejte náhledové obrázky. Přímý odkaz na stažení ani odkaz na obchod s aplikacemi pro pole **App URL** použít nelze. Přihlášku zadává autor nástroje. [Zpráva o spuštění Printables Apps](https://3dprinting.com/news/printables-apps-launches-as-a-new-home-for-browser-based-3d-printing-tools/)
3. V Printables zvolte ověření pomocí HTML meta tagu. Vložte tag `printables:app` s hodnotou od Printables do části `<head>` v kořenovém `index.html`. Po nahrání této změny do `main` počkejte na nasazení aktualizované stránky.
4. V Printables spusťte **Verify** a poté odešlete přihlášku ke schválení. Ověřovací tag ponechte na veřejné stránce. Podle popisu služby se ověření kontroluje průběžně. [Podmínky ověřování Printables Apps](https://3druck.com/en/programs/printables-launches-app-catalog-for-web-tools-related-to-3d-printing-38167727/)

Oficiální [oznámení Printables](https://www.printables.com/article/introducing-apps-a-new-home-for-3d-printing-tools-0dByyy5) při kontrole vracelo HTTP 403. Kroky k přihlášce vycházejí ze zveřejněných popisů této funkce.
