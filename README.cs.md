# Color2Mesh

<img src="web/color2mesh-logo.png" alt="Logo Color2Mesh" width="72" height="72">

[English documentation](README.md) · [Přehled změn](CHANGELOG.md) · [GitHub Pages](PUBLISHING.md)

Lokální převod plochého vícebarevného obrázku na vícebarevný 3MF pro FDM tisk.

Po načtení obrázku má delší strana modelu 200 mm. Výchozí tloušťka je 1 mm a hloubka probarvení 0,6 mm.

Detekce vybírá odstíny přímo ze vzorku obrázku.

**Stabilní verze v1.3 · Color Processing 2.0** · Interní sestavení `1.30.0` · Formát projektu 8

[Poznámky k vydání v1.3 (anglicky)](RELEASE_NOTES_v1.3.md) · [v1.2 · User Interface & Workflow](RELEASE_NOTES_v1.2.md) · [v1.1 · Image Editing & Geometry](RELEASE_NOTES_v1.1.md)

U náhledu můžete obrázek oříznout, překlopit a ručně přebarvit. Pro větší náhled skryjte panel nastavení. Když sbalíte jen některé sekce, v jejich záhlaví dál uvidíte zvolené hodnoty. Přehled vydání otevřete tlačítkem **Co je nového**.

### Pracovní plocha a nastavení

Na počítači skryjete nebo zobrazíte panel nastavení ikonou vedle přiblížení. Náhled zachová zvolené přiblížení. Prohlížeč si rozložení pamatuje nezávisle na projektu. Na úzké obrazovce je nastavení vždy pod náhledem. Pokud hodnota vyžaduje opravu, otevře se příslušná sekce.

Ve sbalené sekci **Detaily a tisk** uvidíte styl převodu, úroveň detailů, trysku a ručně nastavenou velikost pixelu. Souhrn **Podklad a rámeček** zohledňuje skutečné použití barev. Při probarvení celé tloušťky nevzniká podkladová vrstva. Barva podkladu se ale může použít na výplň otvorů v obrysu podle průhlednosti. Tu aplikace pozná z vypočteného náhledu.

V horní liště otevřete obrázek nebo projekt, uložíte projekt a vyexportujete PNG nebo 3MF. U náhledu najdete vedle sebe ořez, vodorovné a svislé překlopení a štětec pro ruční přebarvení. Tlačítko **EasyPrint / PrusaSlicer** otevře možnosti předání modelu. Pod náhledem najdete rozměry, přehled materiálů, upozornění a doporučení pro generátor stěn Arachne.

Štětcem u náhledu otevřete **Ruční přebarvení**. Vyberte režim a klikněte na barevný vzorek nebo vyberte cílový filament podle názvu. Vedle obrázku jsou také tlačítka pro krok zpět, vymazání úprav a aktualizaci náhledu. Na telefonu najdete nástroje nad obrázkem. Změny jednotlivých pixelů potvrďte tlačítkem **Aktualizovat náhled**.

Panel nastavení má šest sekcí. Při prvním spuštění jsou otevřené **Detekce barev**, **Paleta barev** a **Rozměry modelu**. V sekci **Paleta barev** pod tlačítkem **Přidat barvu** najdete **Uložené palety**. Zde můžete paletu použít, uložit nebo smazat. Podle potřeby otevřete **Obrys modelu**, **Podklad a rámeček** nebo **Detaily a tisk**. Na záhlaví klikněte nebo použijte Enter či mezerník. Dvě tlačítka nad sekcemi rozbalí či sbalí všech šest najednou. Sbalené sekce zobrazují souhrny hodnot. Prohlížeč si otevřené sekce pamatuje pro danou adresu aplikace nezávisle na projektu. Sbalení zachová náhled i rozpracované úpravy.

Na telefonu má horní lišta jeden řádek ikon. Oranžovým tlačítkem vlevo otevřete obrázek, oranžovým tlačítkem vpravo vyexportujete 3MF. Mezi nimi jsou zleva ukázkový obrázek, otevření projektu, uložení projektu, export PNG a předání do sliceru. Tyrkysová označuje zvolený náhled a aktivní překlopení. Klávesou Tab přejdete na další ovládací prvek, Enter nebo mezerník stiskne vybrané tlačítko. Název samostatné ikony zobrazíte najetím myší.

Prostřední tlačítko přiblížení ukazuje **Přizpůsobit** nebo aktuální procento. Kliknutím na něj přizpůsobíte náhled oknu. Při změně jazyka či motivu zůstane přiblížení i paleta zachovaná. Ikony jsou přímo součástí stránky a fungují offline.

## Spuštění v prohlížeči

Pro práci offline otevřete statickou aplikaci na GitHub Pages s připojením k internetu, vytvořte náhled a jednou exportujte 3MF. Příště použijte stejnou adresu a profil prohlížeče. Vymazáním dat webu odstraníte mezipaměť i knihovny uložené v prohlížeči.

Webová verze ověřuje aktualizace při spuštění, po návratu po delší pauze a při obnovení připojení. Jakmile je aktualizace připravená, aktivní prázdná karta se sama obnoví. Prázdná karta na pozadí se obnoví až při návratu. Při práci s obrázkem můžete vybrat **Později**. Před volbou **Aktualizovat** uložte projekt jako soubor `.c2m`. Každá karta se rozhoduje o obnovení samostatně. Převod probíhá ve vašem zařízení. Viz [návod pro GitHub Pages](PUBLISHING.md).

Při prvním přechodu z verze bez upozornění na aktualizaci nejprve uložte projekt. Po instalaci nového Service Workeru může být potřeba stránku jednou běžně obnovit. Ruční mazání dat webu může odstranit vlastní knihovnu filamentů. Lokální Pythonový server i EXE používají soubory nainstalované v počítači.

## Spuštění na Windows

1. Rozbalte celý ZIP do své složky, například `D:\Color2Mesh`.
2. Pokud ještě nemáte kompatibilní Python, nainstalujte aktuální 64bitový Python 3.14 a přidejte ho do PATH.
3. Spusťte **Spustit_Color2Mesh.cmd**. Při prvním spuštění vytvoří virtuální prostředí `.venv` a stáhne potřebné Python knihovny. Potřebuje tedy připojení k internetu pouze při instalaci.
4. Aplikace se otevře v běžném prohlížeči na `http://127.0.0.1:8787/`. Okno příkazového řádku musí zůstat otevřené. Tlačítko **Ukončit** nebo Ctrl+C v příkazovém řádku aplikaci ukončí.

Pokud port 8787 používá jiná aplikace, nejprve ji ukončete, případně ručně spusťte `.venv\Scripts\python.exe app.py --port 8788`. Uložené uživatelské palety jsou v prohlížeči vázány na použitý port.

### Volitelné vytvoření vlastní EXE

Po prvním spuštění a ukončení aplikace lze spustit `Vytvorit_EXE.cmd`. Nainstaluje PyInstaller a pokusí se vytvořit přenosnou složku `dist\Color2Mesh`. Spustitelný soubor je uvnitř této složky a musí zůstat s ostatními soubory. Samotné EXE není součástí zdrojových souborů.

## Pracovní postup

Tlačítko **Ukázkový obrázek** načte portrét s průhledným pozadím. V sekci **Obrys modelu** se automaticky zvolí **Podle průhlednosti obrázku**, aby model kopíroval siluetu postavy. Vlastní soubor otevřete tlačítkem **Otevřít obrázek**.

- Při prvním spuštění se aplikace otevře v angličtině. V záhlaví vyberte **Čeština**. Prohlížeč si volbu pro danou adresu zapamatuje a přepnutí zachová rozpracovaný model.
- Otevřete nebo přetáhněte PNG, JPG, WEBP, BMP nebo TIFF do pracovní plochy.
- Zvolte automatické rozpoznání nebo cílový počet 2–9 barev. Přesná malá paleta se zachová; fotografie se redukují bez ditheringu.
- **Zdrojová barva** řídí rozdělení pixelů. **Filament** řídí výslednou barvu ve 3MF. Změnou filamentu můžete přebarvit oblast bez změny rozdělení. Stejné cílové barvy se sloučí do jednoho materiálu.
- Pro úpravu kliknutím otevřete **Ruční přebarvení** ikonou štětce vedle náhledu, zvolte cílový filament a klikněte do záložky **Výsledek**. Režim **Souvislá oblast** vybírá pixely spojené hranou. **Všechny oblasti barvy** přebarví také oddělené části se stejným filamentem. Tlačítko **Zpět** vrátí poslední zásah a **Zrušit úpravy** obnoví automatické rozdělení.
- Režim **Více oblastí** zvýrazní souvislé oblasti, na které kliknete. Druhé kliknutí oblast odebere. Zvolte cílový filament a stiskněte **Sloučit výběr**. Celé sloučení lze vrátit jedním krokem a uložit do projektu.
- Pro drobné opravy zvolte **Jeden pixel** a případně **Přiblížit na pixely**. Kliknutí ihned změní jednu buňku pracovního rastru. Po dokončení klikněte na **Aktualizovat náhled** a poté můžete stáhnout PNG nebo 3MF. Rozpracované pixelové zásahy lze vrátit a uložit do projektu i před aktualizací. Pokud nové rozlišení změní mřížku, aplikace takový zásah přeskočí, dokud mřížku neobnovíte.
- Po změně rozlišení, čištění nebo palety se ruční zásahy znovu použijí na uloženém místě, pokud tam stále odpovídá původní filament daného zásahu. Přeskočené zásahy aplikace označí ve výsledku. Načtení jiného obrázku zahájí nové úpravy.
- **Uložit projekt** vytvoří soubor `.c2m` se zdrojovým obrázkem, paletou, rozměry, nastavením náhledu a historií přebarvení. Tlačítko **Otevřít projekt** obnoví vše pro další úpravy. Soubor obsahuje samotný obrázek, což je dobré zohlednit při sdílení.
- Vlastní palety lze uložit do prohlížeče. Výchozí profil Portrét – 5 barev obsahuje White, Black, Blood Red, Skin a Grey.
- Zadejte šířku, výšku, celkovou tloušťku a hloubku probarvení. Volba zachování poměru stran vychází z rozměrů originálu.
- Podklad zvolte z aktuální palety barev. Hloubka rovná tloušťce znamená žádný podklad. Starší projekt s vlastní barvou zadní strany použije nejbližší barvu v paletě.
- Orientace obrazem dolů otáčí geometrii o 180° kolem osy X, takže po otočení výtisku nebude obraz zrcadlený.
- **Styl převodu** určuje, jak se připraví barevné plochy. **Standardní** používá přímé přiřazení palety, **Geometrický** sjednocuje barvy v trojúhelníkových ploškách a **Detailní** před přiřazením palety zvýrazní místní kontrast. Rozlišení, čištění ostrůvků a vyhlazení obrysů se dál nastavují samostatně.
- Výchozí velikost pixelu odpovídá průměru trysky, například 0,30 mm pro trysku 0,30 mm. Vypnutím volby **Velikost pixelu podle trysky** můžete použít ruční hodnotu. Velikost pixelu určuje cílové rozlišení. Skutečné je omezené vstupním obrázkem a nejvýše 1400 pixely na delší straně před lokálním ošetřením hran.
- Minimální ostrůvek v mm² sloučí malé souvislé plochy se sousedícím odstínem. Automatické minimum podle trysky je heuristika 3 × průměr²; hodnotu lze nastavit ručně (0 bez odstraňování).
- Nabídka **Úroveň detailu** nastaví současně velikost pixelu a minimální ostrůvek. **Jemná** (0,25 mm a 0,1 mm²) zachovává drobné tahy. **Vyvážená** (0,30 mm a 0,5 mm²) se hodí pro ploché geometrické tvary. **Zjednodušená** (0,60 mm a 1,5 mm²) více potlačí texturu. Hodnoty lze pak upravit samostatně.
- Volba **Vyhladit obrysy** je ve výchozím stavu vypnutá. Nahrazuje pravoúhlé schody na společných hranicích dvou barev diagonálami. Vnější rozměry modelu a spoje tří a více barev zůstávají zachované.
- Náhled lze zvětšit a přepnout na originál. PNG má maximálně 1400 px na delší straně. Při zapnutém vyhlazování může obsahovat mezilehlé odstíny na hranách. Barvy filamentů ve 3MF odpovídají paletě.
- Exportujte **3MF**. Slicer by měl model načíst jako sestavu s pojmenovanými díly a barvami. Filamenty případně přiřaďte ručně; soubor neobsahuje tiskový profil konkrétní tiskárny.

Pro tisk tenkých linek zvolte v PrusaSliceru **Nastavení tisku → Vrstvy a perimetry → Generátor obvodových stěn → Arachne**. Po slicování v náhledu vrstev zkontrolujte, zda jsou tenké linky vidět.

### EasyPrint a PrusaSlicer

**Exportovat 3MF** uloží standardní sestavu do počítače. Tlačítko **Odeslat 3MF na Printables** odešle jeden soubor 3MF s díly seskupenými podle barev. Oba odkazy na slicery používají tentýž soubor.

Soubor pro EasyPrint obsahuje jeden objekt a jeden pojmenovaný díl pro každou použitou barvu. Díl nese cílovou barvu HEX, název filamentu a číslo nástroje. Oddělené ostrůvky zůstávají na původních místech. Barvy jsou také přiřazené trojúhelníkům. Tiskový profil nastavíte ve sliceru. Po importu zkontrolujte skutečné cívky.

Pokud se předání nezdaří, tlačítkem **Odeslat přímo do EasyPrint** odešlete hotové 3MF znovu formulářem v nové kartě. **Stáhnout 3MF** uloží tentýž model pro ruční otevření v PrusaSliceru bez dalšího odesílání a přepočtu.

V horní liště vyberte **EasyPrint / PrusaSlicer** a potvrďte **Odeslat 3MF na Printables**. Potom otevřete model v nové kartě EasyPrint nebo v nainstalovaném PrusaSliceru s povoleným stahováním z webu. Na telefonu a tabletu se nabízí jen EasyPrint. Před slicováním zkontrolujte přiřazení filamentů.

Obě zkratky využívají [službu Printables](https://slicer.printables.com/developers/import). Teprve po potvrzení se odešle model včetně náhledu a názvů materiálů pod obecným názvem bez jména zdrojového obrázku. Dočasný odkaz funguje 30 minut. Printables uvádí automatické smazání uložených dat do jednoho dne a limit 100 MB. Tlačítko **Exportovat 3MF** ukládá model místně a funguje i bez internetu.

## Ořez obrázku

Po načtení obrázku nebo ukázky klikněte vedle tlačítek projektu na ikonu dvou překřížených rohů **Oříznout obrázek**. Editor vždy ukáže celý originál. Zvolte **Volný ořez** nebo poměr 1:1, 2:3, 3:4, 4:5, 9:16, 3:2, 4:3, 5:4 či 16:9. Tažením výřez posunete, za rohy a hrany změníte velikost. Šipky posouvají výřez, Alt + šipky upravují velikost a Shift zvětšuje krok. Rozměry jsou v pixelech původního obrázku.

Po stisknutí **Potvrdit** se z výřezu přepočítá náhled i podklady pro PNG a 3MF. Delší strana si zachová aktuální rozměr v milimetrech. Tloušťka, hloubka probarvení a ručně vybraná barva podkladu zůstanou zachované. Automatická detekce vychází z výřezu, ruční palety, zamčené odstíny a přiřazené filamenty se zachovají. Změnou výřezu se odstraní ruční úpravy oblastí a pixelů, protože jejich souřadnice platily pro předchozí obraz. Pokud je chcete uchovat, uložte si předem projekt.

**Zrušit** nebo Escape zahodí rozepsanou změnu. Pro odstranění ořezu zvolte **Obnovit původní obrázek** nebo **Bez ořezu** a potvrďte. Projekt `.c2m` obsahuje **celý původní soubor** včetně částí mimo výřez. Formát projektu 8 ukládá také obě překlopení, ručně přidané barvy, zvolený i použitý počet barev, obrys, poloměry i stav propojení rohů. Starší projekty se otevřou bez překlopení a s původním přiřazením barev. Projekty z verze 6 zachovají poloměry rohů. Verze 5 zachová výřez, verze 1–4 se otevřou bez ořezu.

## Překlopení motivu

Vedle ořezu zvolte **Překlopit vodorovně** nebo **Překlopit svisle**. Opakovaným stiskem vypnete příslušný směr. Oba směry lze kombinovat. Při dalším otevření ořezu uvidíte celý obrázek ve zvolené orientaci a vybrané stejné pixely. Zrušení dialogu ponechá potvrzený výřez.

S motivem se překlopí průhlednost i ruční úpravy. Původní soubor, rozměry modelu, nezávislé poloměry rohů a přiřazení filamentů zůstanou zachované. Náhled výsledku, PNG i oba způsoby exportu 3MF používají stejnou orientaci.

## Přidání barvy bez změny obrázku

1. Po obarvení čtyřmi barvami klikněte na **＋ Přidat barvu**. Pátý řádek má označení **Ruční**. Zadejte název, HEX nebo vyberte filament. Obrázek dál používá původní čtyři zdrojové barvy i po změně rozměrů.
2. Další barvou můžete upravit pixely, přebarvit nebo sloučit oblasti, vytvořit podklad, rámeček nebo odsazení obrysu. Výplň otvorů používá odstín podkladu. Přehled materiálů ukazuje využití jednotlivých barev. Nepoužité odstíny nezabírají místo v 3MF.
3. Chcete-li pátý odstín zahrnout do nové detekce, klikněte na **Ruční**. Tím barvu uzamknete. Vyberte **5 barev** a klikněte na **Použít obarvení**. Při párování filamentů vypněte pro nový výpočet oblastí volbu **Zachovat stávající oblasti a přebarvení**. Nový výpočet může nahradit odemčené řádky.
4. Nepoužitý řádek odstraníte tlačítkem **×**. Nejprve jej odemkněte. Aplikace chrání barvy potřebné pro obrázek, geometrii nebo historii úprav. Paleta pojme až devět řádků včetně nepoužitých. Shodné cílové HEX sdílejí jeden materiál.

## Obrys modelu

Volba **Obrys modelu** určuje půdorys výtisku. **Obdélník** zachová původní postup, **Zaoblený obdélník** zpřístupní poloměry rohů. **Podle průhlednosti obrázku** vychází z alfa kanálu potvrzeného výřezu. Původní obrázek zůstane uložený celý. Volba je dostupná, když výřez obsahuje různé hodnoty průhlednosti a viditelné i průhledné části.

### Podle průhlednosti obrázku

1. Otevřete průhledný PNG, WebP nebo jiný podporovaný obrázek s alfa kanálem. Potvrďte výřez a nastavte šířku a výšku v milimetrech. Ty určují měřítko **celého výřezu** včetně průhledných okrajů.
2. Vyberte **Podle průhlednosti obrázku**. Šachovnice ukazuje prostor mimo model. **Práh průhlednosti** ponechá pixely s hodnotou alfa rovnou prahu nebo vyšší (0–255, výchozí 128). Pixely s nulovou hodnotou alfa se vždy vynechají.
3. Zadejte **Odsazení obrysu** v mm. Kladné hodnoty přidají pás v barvě z palety, záporné hodnoty uberou materiál z okraje. Výchozí hodnota je 0. Výsledné rozměry uvidíte pod nastavením obrysu. Model může přesáhnout původní rozměry a motiv si přitom zachová měřítko. Maximální délka výsledné strany je 2000 mm.
4. **Vyhlazení obrysu** (0–100) zjemní schody na hranách. Nula zachová původní obrys. **Minimální plocha objektu** odstraní samostatné ostrůvky podle plochy v mm². Volba **Pouze největší objekt** ponechá největší souvislou část. Pro čištění barevných oblastí uvnitř motivu slouží samostatná volba.
5. Volba **Zachovat vnitřní otvory** vytvoří skutečné průchozí otvory. Po vypnutí se vyplní barvou podkladu. Rámeček, barevné vrstvy i podklad kopírují stejný obrys. Výsledný tvar se projeví v PNG i 3MF. Více oddělených částí může při tisku vyžadovat samostatnou manipulaci.

Změna rozměrů, zaoblení nebo obrysu podle průhlednosti zachová všechny barvy v původním pořadí, i když některé zmizí z náhledu. Zůstanou i přiřazené filamenty, zámky a priority, ruční úpravy a barvy podkladu, rámečku a odsazení.

Pro nový výběr barev zvolte v sekci **Detekce barev** zdroj **Automaticky** a klikněte na **Použít obarvení**. Detekce vychází z viditelné části aktuálního výřezu uvnitř obrysu a respektuje nastavený práh průhlednosti a zamčené barvy. Projekt uloží původní obrázek, výřez i nastavení obrysu. Formát 8 otevírá také starší projekty s obdélníkem nebo uloženými poloměry rohů.

Aplikace vzorkuje obrys do 1400 pixelů na delší straně a zpracovává ho v milimetrech. Velmi drobné detaily mohou po změně měřítka, odsazení či vyhlazení zaniknout. Náhled a výsledné rozměry odpovídají vnějším hranicím hotového modelu. Tenké prvky zkontrolujte ve sliceru.

## Zaoblení rohů

Po potvrzení výřezu zadejte v části **Zaoblení rohů** poloměr v milimetrech nebo použijte posuvník. Tlačítko **Maximum** nastaví všem rohům polovinu kratší strany. Ze čtverce 100 × 100 mm tak vznikne kruh o poloměru 50 mm, z obdélníku 200 × 100 mm kapsle. Tlačítko **Vynulovat** obnoví obdélník se stejným výřezem.

Po vypnutí volby **Propojit všechny čtyři rohy** můžete každý roh nastavit zvlášť. Součet sousedních poloměrů smí dosáhnout nejvýše délky společné strany. Při zmenšení modelu aplikace příliš velké poloměry automaticky omezí.

Obrys v náhledu se mění už při tažení. PNG má mimo obrys průhledné pozadí. V modelu 3MF kopírují stejný obrys barevné oblasti, volitelný rámeček i podklad. Tloušťka a hloubka probarvení zůstávají stejné.

## Co je nového

Tlačítko **Co je nového** otevře přehled vydání v1.3, v1.2, v1.1 a v1.0 od nejnovější po nejstarší. Po otevření tečka zmizí. Prohlížeč si pamatuje přečtenou revizi. Přehled funguje i offline.

## Kompatibilita a omezení

- Verze v1.3 otevírá projekty formátů 1–8. **Uložit projekt** zapisuje formát 8. Pokud stále používáte v1.0, ponechte si také původní soubor. Projekt s ořezem obsahuje celý zdrojový obrázek.
- Vždy je aktivní jeden typ obrysu. Poloměry rohů patří k zaoblenému obdélníku. Obrys podle průhlednosti využívá alfa kanál obrázku. Souvislé bílé pozadí JPEG zůstane součástí motivu.
- Barevné přechody, úzké mezery a tenké linky se mohou při převodu na tiskové rozlišení změnit. Před tiskem zkontrolujte náhled vrstev a přiřazení filamentů.
- PNG i standardní 3MF můžete po uložení aplikace do mezipaměti exportovat offline. Předání na Printables vyžaduje internet. Pokud prohlížeč hlásí práci offline, zavřete dialog sliceru a zvolte **Exportovat 3MF**.

## Detekce barev

Když je zdroj barev nastavený na **Automaticky**, vyberte metodu detekce a stiskněte **Použít obarvení**.

- **Vyvážená** je výchozí pro ilustrace i fotografie. Nejprve hledá jednobarevné plochy a podle potřeby vybírá reprezentativní odstíny.
- **Plochá grafika** vybírá v každé skupině podobných odstínů nejčastější vhodnou barvu přímo z obrázku. Hodí se pro loga a kresby.
- **Fotografie** upřednostňuje věrnost tónů ve stínech, světlech a přechodech.
- **Výrazné barvy** zvýhodňují menší souvislé plochy sytých barev. Celková barevná věrnost může klesnout.

### Pokročilé nastavení barev

Jako zdroj barev zvolte **Automaticky** a jako metodu **Výrazné barvy**. Pod metodou rozbalte **Pokročilé nastavení barev**.

- **Ochrana drobných barev** zvyšuje šanci, že se do palety dostane barva malého souvislého detailu. Vyberte **Vypnuto** (0), **Mírná** (4), **Standardní** (8, výchozí) nebo **Silná** (12). I při vypnutí má sytost dál vliv. Silnější ochrana může vytlačit častější odstín a nezaručí vytisknutí detailu.
- **Potlačit izolovaný barevný šum** je ve výchozím stavu zapnuté. Snižuje vliv rozptýlených pixelů na výběr barev. Pokud zmizí drobný akcent, zkuste volbu vypnout. Nemění pixely zdroje ani minimální tisknutelnou velikost.
- **Obnovit výchozí** vrátí standardní ochranu a zapne potlačení šumu. Náhled a ruční úpravy zůstanou zachované až do nové detekce tlačítkem **Použít obarvení**. Pro porovnání obou výsledků si nejprve uložte kopii projektu.

Upozornění pod nastavením rozlišuje čekající volby od naposledy použitých. Projekt ukládá obojí do volitelných polí formátu 8. Při otevření starého projektu se obnoví uložená paleta. Pro příští detekci v režimu Výrazné barvy je připravená standardní ochrana se zapnutým potlačením šumu. Při potvrzení ořezu se použijí naposledy potvrzené hodnoty detekce. Přesné barvy používají dosavadní pravidla. Při adaptivní detekci platí volby Výrazných barev i uvnitř zaobleného obrysu a obrysu podle průhlednosti. Párování filamentů využívá vlastní zdroj barev.

Ve v1.3 vybírá jádro K10 odstíny z aktuálního výřezu. **Automaticky** určuje počet barev stejně jako ve v1.2. Pokud se všechny barvy vzorku vejdou do limitu až devíti barev, zůstanou zachované i jednotlivé izolované pixely. Podobné odstíny mohou tvořit jednu skupinu, takže výsledná paleta může mít méně barev, než jste zadali. U zaoblených rohů a obrysu podle průhlednosti se K10 používá uvnitř skutečného motivu. Histogram a prostorové váhy nezapočítávají pixely mimo motiv včetně mezer a otvorů; samotný obrys nevytváří barevnou hranu.

Samotná změna metody zachová paletu i úpravy. Před novou redukcí si uložte kopii projektu. Při otevření projektu se obnoví uložené barvy i ruční úpravy. Nová detekce může trvat déle, zejména ve webové verzi.

Projekt ukládá vybranou metodu. **Obnovit automatické obarvení** vrátí režim **Vyvážená**. Při práci s katalogem nebo knihovnou určuje dostupné odstíny výběr filamentů.

### Proč se může paleta lišit od starších výsledků

Při otevření projektu se načte uložená paleta. Po kliknutí na **Použít obarvení** může K10 vybrat jiné odstíny. U průhledného motivu například uvolní místo barva pozadí, kterou zakryl obrys. Zamčený odstín zabere jedno místo a ovlivní výběr ostatních. U metod Fotografie a Výrazné barvy může při pěti a více odstínech získat místo malý kontrastní detail. Pro porovnání použijte stejný výřez, obrys, počet barev, zámky a nastavení ochrany.

### Automatická ochrana detailů

Při detekci pěti a více odstínů metoda Fotografie zohledňuje souvislé místní kontrasty jasu a Výrazné barvy hledají nedostatečně zastoupené syté odstíny. Alternativa musí snížit váženou chybu detailů a vejít se do limitu globální a místní barevné chyby. Chrání se i již dobře zastoupené souvislé syté akcenty. Síla ochrany v režimu Výrazné barvy řídí kompromis; volba Vypnuto vynechá automatickou ochranu detailů v této metodě. Analýza nerozpoznává obličeje, nezvyšuje počet materiálů ani nepřepisuje výslovné priority. Nezaručuje vytisknutí detailů; pokud důležitý odstín chybí, použijte kapátko prioritní barvy.

### Prioritní barvy

Zámek vedle řádku zachová zdrojový odstín, filament a název. Při automatickém zdroji barev tlačítko **Použít obarvení** vyhradí uzamčené řádky v rámci zvoleného počtu a optimalizuje jen zbývající zdrojové odstíny. Pro výběr důležité barvy klikněte na **Vybrat prioritní barvu**, na zdrojový vzorek řádku, který chcete nahradit, a poté na viditelný odstín v originálu. Barva se získá ze zobrazeného náhledu originálu. Pokud se filament stále shoduje se zdrojovou barvou a nemá přiřazený katalogový záznam, změní se oba vzorky; jinak zůstane přiřazený filament zachován. Řádek se uzamkne a náhled aktualizuje. Tlačítko **Použít obarvení** spustí úplnou detekci s prioritami. Výběr zrušíte klávesou Esc nebo stejným tlačítkem. Uzamčená ruční barva se zapojí až po výslovném použití obarvení. Pokud je počet zámků větší než požadovaný počet barev, odemkněte nepotřebný řádek. Projekt formátu 8 již zámky ukládá. Priorita nezaručuje tisknutelnost detailu a zabírá místo jiné barvě.

## Práce se skutečnými filamenty

1. V první části nastavení zvolte zdroj barev **Automaticky**, **Podle výrobce** nebo **Podle vlastní palety** a nastavte počet barev. Vlastní zdroj může být celá knihovna, pojmenovaná sada nebo uložená paleta. Filtr výrobců zužuje materiály a oba výběry pak zužují nabídku produktových řad. Prázdný výběr zahrnuje všechny dostupné hodnoty.
2. Tlačítko **Použít obarvení** zredukuje originál na zvolený počet barev bez ditheringu. Pokud zdroj filamentů nabízí méně různých odstínů, použije dostupný počet.
3. Volba **Zachovat stávající oblasti a přebarvení** je výchozí, pokud počet barev odpovídá aktuální paletě nebo je nastavený automaticky. Tlačítko **Použít obarvení** v tomto režimu spáruje odstíny pomocí CIEDE2000 a pro různé skupiny materiálů vybírá různé HEX odstíny. Rozbalením řádku otevřete porovnání barev, odchylku ΔE₀₀ a alternativy. Barvu můžete uzamknout proti přepočítání. **Obnovit původní paletu** vrátí i ruční úpravy z doby před přepočtem. **Obnovit automatické obarvení** nastaví automatický zdroj a počet barev a odstraní zámky i ruční přebarvení.
4. Tlačítko **Spravovat filamenty a sady** otevře samostatný dialog. Zde přidáte filamenty, zaškrtáte členy sady nebo sadu zkopírujete. Při filtrování knihovny na sadu se nové položky přidají i do ní. Knihovnu lze přenést jako JSON. Uložené barevné palety můžete použít, uložit nebo odebrat v části **Palety**.
5. Při výběru konkrétního počtu barev náhled ukáže, kolik filamentů model vůči této hodnotě skutečně využívá.

Přibalený katalog obsahuje aktivní PLA a PETG varianty s jedním referenčním HEX od výrobců Anycubic, Aurapol, Bambu Lab, Creality, ELEGOO, eSUN, Fiberlogy, Polymaker, Prusament, Snapmaker a SUNLU a také PLA od Panchromy. Aktualizaci katalogu provádí správce projektu při vydání. Katalog a knihovna fungují i bez připojení.

V **Rozměrech modelu** nastavte šířku rámečku a vyberte jeho barvu z palety obrázku. Nula rámeček vypne. Rámeček leží uvnitř modelu a zaokrouhluje se podle pracovní mřížky. Náhled uvádí skutečnou šířku. U starších projektů se vlastní barva rámečku nebo zadní strany převede na nejbližší odstín z palety. Díly v 3MF mají v názvu barvu a hodnotu HEX.

Přibalený katalog lze znovu vytvořit příkazem `node tools/import-filaments.cjs`. Pro přidání dalších výrobců předejte příkazu jejich identifikátory v Open Filament Database. Datový soubor uvádí verzi a zdroj. Povrchová úprava vychází z vlastností a názvů výrobků v katalogu. Bez dostupného údaje zůstává pole prázdné. [Dokumentace Open Filament Database](https://openfilamentdatabase.org/docs) · [CIEDE2000](https://hajim.rochester.edu/ece/sites/gsharma/ciede2000/)

## Technické detaily

- Místní server naslouchá na adrese 127.0.0.1. Statická verze převádí obrázky přímo v prohlížeči. Dočasná data relace se drží v paměti. Vstup může mít nejvýše 35 MiB a 40 milionů pixelů. U obdélníku a zaobleného obdélníku se průhlednost složí na bílé pozadí. Pro výřez podle průhlednosti aplikace zachovává alfa kanál.
- Geometrie respektuje rastr materiálových oblastí. Diagonálně se dotýkající plochy se opraví lokálními rohovými záplatami, nikoli překrývajícími se tělesy.
- Každá plocha je triangulována s respektováním obrysů i otvorů. Před exportem se kontroluje uzavřenost sítě, orientace všech hran, nulové plochy trojúhelníků a shoda objemu. Model se uloží ve standardním 3MF Core s barevnými materiály a jednou sestavou.
- Převod není AI stylizace a nepřekresluje obličeje. Nejlépe fungují už zjednodušené obrázky s plochými barvami.
- Rozpoznání palety je heuristické; barevné přechody, komprese a antialiasing mohou vyžadovat ruční doladění.
- Obrysy tvoří úsečky. Tenčí části než šířka extruze nejsou zárukou tisknutelnosti. Tiskový čas, spotřeba skutečného filamentu a purge/wipe věž závisejí na nastavení sliceru. Zobrazený objem je geometrický objem modelu.
- Velmi detailní nebo šumové obrázky mohou při exportu potřebovat více paměti. Při překročení limitu milionu hran mezi materiály export bezpečně zastaví; zvětšete velikost pixelu nebo minimální plochu ostrůvků.

## Soubory a další vývoj

Externí reference K10 popisuje výběr před automatickou ochranou detailů (C3). Přísnou shodu ověřujte na sestavení 1.28.0 bez aktivních priorit. Pro porovnání produkční detekce s externí referencí K10 spusťte v prostředí projektu `python -B tests/verify_k10.py <adresář-sady>`. Přepínač `--prior` ověří starší sadu palet. Kontrola čte místní podklady a hlásí pořadí barev, automatické počty, otisky PNG a shodu pixelů. S přepínačem `--strict-png` vyžaduje v referenčním prostředí i shodu všech bajtů souborů PNG. Sadu uchovávejte mimo repozitář. Přepínač `--vivid` ověří 60 konfigurací etapy B a 12 výchozích kombinací proti etapě A.

- `app.py` – lokální HTTP rozhraní
- `conversion.py` – společné převodní operace obou režimů
- `palette.py` – detekce palety, přiřazení, čištění a ruční přebarvování ploch
- `filaments.py`, `color_distance.py` – přiřazení filamentů, CIEDE2000 a redukce podle dostupných barev
- `web/data/filaments.json` – přibalený výběr z katalogu Open Filament Database
- `project.py` – formát a ověření souborů projektů
- `footprint.py`, `masks.py`, `web/corners.js`, `web/masks.js` – obrysy v rovině XY, geometrické masky a oříznutí náhledu
- `geometry.py` – obrysy, triangulace, validace a export 3MF
- `web/` – GUI (HTML, CSS, JavaScript)
- `tests/test_core.py` – automatické testy převodu, spustit `.venv\Scripts\python.exe tests\test_core.py`
- `requirements.txt` – závislosti

Automatické testy a běh aplikace jsou ověřené na Windows. Sestavení EXE vyžaduje samostatné ověření.

## Plán vývoje

- **v1.1 · Image Editing & Geometry** — předchozí verze.
- **v1.2 · User Interface & Workflow** — předchozí verze.
- **v1.3 · Color Processing 2.0** — stabilní verze. K10 vybírá barvy podle motivu a obrysu, respektuje priority a chrání drobné detaily.

Vlastní SVG nebo PNG masky a další možnosti rámečků jsou náměty pro budoucí vývoj bez určeného termínu.

## Licence

Rozhraní používá místní výběr ikon [Lucide](https://lucide.dev/) 0.468.0 (ISC). [Autoři a licence](web/data/LUCIDE-LICENSE.txt).

Color2Mesh je dostupný pod [licencí MIT](LICENSE). Přibalená data Open Filament Database jsou distribuována pod vlastní licencí MIT. Autorská práva náleží SimplyPrint ApS a přispěvatelům Open Filament Database, © 2025. [Open Filament Database](https://github.com/SimplyPrint/open-filament-database) · [Původní licence MIT](web/data/OFDB-LICENSE.txt)
