# GitHub Pages a Printables Apps

## Místní ověření webové verze

Statická sestava používá stejné převodní jádro jako verze pro Windows. Python běží ve webovém workeru přes Pyodide. Z CDN se stahuje pevně určená verze běhového prostředí a potřebné knihovny. Vstupní obrázky, náhledy a 3MF se zpracovávají v zařízení uživatele. [Dokumentace webových workerů v Pyodide](https://pyodide.org/en/314.0.8/usage/webworker.html)

V kořeni projektu spusťte sestavení a statický server.

```powershell
.\.venv\Scripts\python.exe -B scripts\build_pages.py
.\.venv\Scripts\python.exe -B -m http.server 8788 --bind 127.0.0.1 --directory build\pages
```

Otevřete [místní webovou verzi](http://127.0.0.1:8788/). Vyzkoušejte vestavěný obrázek, vlastní soubor a stažení PNG a 3MF. První převod načte knihovny z internetu.

## Až bude schválené zveřejnění

1. V repozitáři na GitHubu vyberte **Settings → Pages → Source → GitHub Actions**. Připravený workflow **Publish Color2Mesh to GitHub Pages** se spouští ručně. Výslednou adresu aplikace ukáže úspěšný krok nasazení. U projektového webu obvykle vypadá jako `https://<vlastník>.github.io/<repozitář>/`. [GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site)
2. Na Printables použijte **Add app**. Vyplňte název, adresu funkční webové aplikace, popis, kategorii a cenu. Přidejte náhledové obrázky. Přímý odkaz na stažení ani odkaz na obchod s aplikacemi pro pole **App URL** použít nelze. Přihlášku zadává autor nástroje. [Zpráva o spuštění Printables Apps](https://3dprinting.com/news/printables-apps-launches-as-a-new-home-for-browser-based-3d-printing-tools/)
3. V Printables zvolte ověření pomocí HTML meta tagu. Jeho hodnotu `content` uložte v repozitáři jako proměnnou `PRINTABLES_APP_VERIFICATION` v **Settings → Secrets and variables → Actions → Variables**. Opakovaně spusťte workflow. Sestavení vloží hodnotu do HTML jako `printables:app`. Hodnota slouží k veřejnému ověření domény a patří pouze do této proměnné.
4. V Printables spusťte **Verify** a poté odešlete přihlášku ke schválení. Ověřovací tag ponechte i v dalších sestaveních. Podle popisu služby se ověření kontroluje průběžně. [Podmínky ověřování Printables Apps](https://3druck.com/en/programs/printables-launches-app-catalog-for-web-tools-related-to-3d-printing-38167727/)

Oficiální [oznámení Printables](https://www.printables.com/article/introducing-apps-a-new-home-for-3d-printing-tools-0dByyy5) při kontrole vracelo HTTP 403. Kroky k přihlášce vycházejí ze zveřejněných popisů této funkce.
