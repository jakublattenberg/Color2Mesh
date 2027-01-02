"use strict";

// Newest version first. Use cs/en lists for short notes or groups for a longer overview.
// Optional date: YYYY-MM-DD. Bump revision when updating notes.
const releases = [
 {
  version:'1.3', revision:7,
  cs:[
   'Barevné jádro K10 nabízí čtyři metody výběru odstínů. Když změníte rozměry nebo obrys, paleta zůstane stejná včetně nepoužitých barev, přiřazených filamentů a ručních úprav. Pro nový výběr uvnitř obrysu klikněte v automatickém režimu na Použít obarvení.',
   'Tlačítkem Ukázkový obrázek otevřete portrét s průhledným pozadím. Obrys modelu sleduje siluetu postavy.',
   'Automatické obarvení teď vybírá odstíny z obrázku podle metody. Vyvážená kombinuje plochy a odstíny, Plochá grafika vybírá typické barvy ploch a Fotografie upřednostňuje věrnost tónů.',
   'Výrazné barvy dávají přednost menším souvislým barevným detailům. Celková barevná věrnost může klesnout.',
   'V metodě Výrazné barvy otevřete Pokročilé nastavení barev. Zvolte ochranu drobných barev, zapněte nebo vypněte potlačení izolovaného šumu a změny potvrďte tlačítkem Použít obarvení.',
   'Projekt si pamatuje použité i zatím nepotvrzené volby. Obnovit výchozí nastaví standardní ochranu se zapnutým potlačením šumu a zachová aktuální náhled.',
   'Automatický počet a přesné barvy v rámci limitu zůstávají zachované. K10 vybírá odstíny z viditelné části motivu uvnitř zaobleného obrysu nebo obrysu podle průhlednosti. Vynechá otvory a průhledné mezery.',
   'Vyberte prioritní odstín z originálu nebo uzamkněte řádek palety. Automatické obarvení vyhradí uzamčené barvy v rámci počtu barev a dopočítá zbývající odstíny.',
   'Při pěti a více barvách Fotografie chrání malé kontrastní tónové detaily a Výrazné barvy zvažují i chybějící syté odstíny. Zohledňují kvalitu celé plochy i jejích částí a zachovávají počet barev.'
  ],
  en:[
   'The K10 colour engine offers four ways to select shades. Changing dimensions or the outline preserves your palette, including unused colours, assigned filaments and manual edits. Select Apply colouring in Automatic mode to sample the current outline again.',
   'Open Sample image to try a portrait with a transparent background. The model follows the silhouette.',
   'Automatic colouring now picks source shades according to the method. Balanced combines flat areas and typical shades, Flat artwork favours common colours within each group, and Photographs prioritises tonal fidelity.',
   'Vivid colours favours small, connected colour accents, which can reduce overall colour fidelity.',
   'Open Advanced colour settings in Vivid colours to adjust small accent protection and suppress isolated colour noise. Select Apply colouring to run a new detection.',
   'Projects remember both applied and pending choices. Reset defaults selects Normal protection and enables noise suppression while keeping the current preview.',
   'Automatic colour count and exact colours within the limit are preserved. K10 samples the visible artwork inside rounded or transparency-based outlines and excludes holes and transparent gaps.',
   'Pick a priority shade from the original or lock a palette row. Automatic colouring reserves locked colours within the selected count and optimises the remaining shades.',
   'With five or more colours, Photographs protects small contrasting tonal details and Vivid colours considers missing saturated hues. Both check overall and local fidelity without adding colours.'
  ]
 },
 {
  version:'1.2', revision:10,
  cs:[
   'Na počítači můžete skrýt panel nastavení a získat víc místa pro náhled. Panel skryjete i zobrazíte stejnou ikonou vedle přiblížení.',
   'Webová aplikace kontroluje nové verze. Když máte otevřený obrázek, můžete aktualizaci odložit a projekt si nejprve uložit.',
   'Na telefonu se všech sedm tlačítek horní lišty vejde do jednoho řádku ikon. Oranžové ikony slouží k otevření obrázku a exportu 3MF.',
   'V horní liště otevřete obrázek nebo projekt, uložíte projekt a vyberete export PNG, 3MF nebo předání do sliceru. Ořez a obě překlopení najdete u náhledu před štětcem.',
   'Uložené palety najdete přímo v sekci Paleta barev pod tlačítkem Přidat barvu.',
   'Šest sekcí nastavení můžete sbalit jednotlivě nebo všechny najednou. I po sbalení vidíte v záhlaví aktuální hodnoty a barvy. Prohlížeč si rozložení zapamatuje.',
   'Štětcem vedle náhledu otevřete ruční přebarvení. Cílový filament vyberete i kliknutím na vzorek. Na telefonu najdete nástroje nad obrázkem.',
   'Nástroje pro úpravy obrázku, palety i export používají stejné ikony Lucide jako nadpisy nastavení. Ikony fungují i offline.',
   'Hlavní akce mají ikonu i text. Přejetím ukazatelem přes samostatnou ikonu zobrazíte název akce. Při procházení klávesou Tab uvidíte zvýrazněné tlačítko.',
   'Tyrkysové zvýraznění ukazuje zvolený náhled a aktivní překlopení ve světlém i tmavém motivu.'
  ],
  en:[
   'On desktop, use the panel icon next to zoom to give the preview more room. Click it again to restore settings.',
   'The web app checks for new versions. With an image open, you can postpone the update and save your project first.',
   'On phones, all seven toolbar actions fit in one row of icons. The orange buttons open an image and export a 3MF.',
   'Use the top toolbar to open an image or project, save a project, export PNG or 3MF, or open a slicer. Crop and both flip buttons sit beside the preview, just before the brush.',
   'Find saved palettes under Add colour in the Colour palette section.',
   'Collapse any of the six settings sections to see its current values or colours. Expand or collapse all at once. Your browser remembers the layout.',
   'Click the brush beside the preview to recolour regions or pixels. Pick a target filament from the swatches. On phones the tools sit above the image.',
   'Local Lucide icons now identify image tools, palette actions, exports and settings sections. They also work offline.',
   'Key actions pair icons with text. Hover over an icon-only button for its name, or use Tab to see which control has keyboard focus.',
   'Teal highlights show the selected preview mode and active flips in both light and dark themes.'
  ]
 },
 {
  version:'1.1', revision:8,
  cs:[
   'Ořízněte obrázek volně nebo podle jednoho z devíti poměrů stran. Projekt uchová i části mimo výřez.',
   'Překlopte motiv vodorovně, svisle nebo oběma směry. Ruční úpravy se přesunou s motivem. Poloměry rohů zůstanou na svém místě.',
   'Zaoblete všechny rohy společně nebo každý zvlášť. Maximum vytvoří ze čtverce kruh a z obdélníku kapsli.',
   'Vytvořte obrys podle průhlednosti obrázku. Upravte práh, odsazení a vyhlazení. Otvory můžete zachovat nebo vyplnit. Vyberte největší objekt nebo odfiltrujte drobné části podle plochy.',
   'Přidejte barvu na ruční přebarvení, rámeček nebo podklad. Obrázek i počet barev pro detekci zůstanou stejné. Přehled materiálů ukazuje, kde se odstín používá.',
   'Při předání do EasyPrint aplikace seskupí oddělené oblasti stejné barvy do jednoho dílu a předá názvy filamentů i jejich odstíny. Před tiskem zkontrolujte přiřazení cívek.',
   'V přehledu Co je nového najdete změny jednotlivých verzí v češtině i angličtině. Po uložení aplikace do mezipaměti ho otevřete i offline.'
  ],
  en:[
   'Crop freely or choose from nine aspect ratios. The project keeps the full image so you can change the crop later.',
   'Flip the artwork horizontally, vertically or both ways. Manual edits follow the image. Each corner keeps its own radius in the model.',
   'Round the corners together or individually. Maximum turns a square into a circle and a rectangle into a capsule.',
   'Trace the outline from image transparency. Adjust the threshold, offset and smoothing, keep or fill holes, and select the largest object or filter small parts by area.',
   'Add a colour for painting, framing or backing while keeping the image and detection count. The material list shows where each colour is used.',
   'EasyPrint now receives one part per used colour, even for disconnected regions, with filament names and shades. Check spool assignments before printing.',
   'Read What’s New in English or Czech, even offline once the app is cached.'
  ]
 },
 {
  version:'1.0', revision:2,
  groups:[
   {
    heading:{cs:'Obrázky a náhled',en:'Images and preview'},
    cs:[
     'Převeďte fotografii nebo ilustraci na plochý vícebarevný model 3MF pro 3D tisk. Otevřete soubor PNG, JPG, WebP, BMP či TIFF, přetáhněte ho do pracovní plochy nebo použijte ukázku.',
     'Přepínejte mezi originálem a výsledkem. Náhled můžete přiblížit, oddálit nebo přizpůsobit velikosti okna.',
     'Rozhraní je v češtině a angličtině se světlým i tmavým motivem. Obrázky se zpracovávají v zařízení. Po prvním převodu můžete pracovat i offline.'
    ],
    en:[
     'Turn photos and illustrations into flat, multicolour 3MF models for 3D printing. Open or drop a PNG, JPEG, WebP, BMP or TIFF file into the workspace, or try the built-in sample.',
     'Switch between the original and the result, zoom in or out and fit the preview to the window.',
     'Choose English or Czech and a light or dark theme. Images are processed on your device. After the first conversion, you can work offline.'
    ]
   },
   {
    heading:{cs:'Detekce barev a palety',en:'Colour detection and palettes'},
    cs:[
     'Nechte aplikaci určit počet barev nebo vyberte 2 až 9 odstínů. Když se původní barvy vejdou do zvolené palety, aplikace zachová jejich přesné odstíny.',
     'Vyberte metodu podle předlohy: Vyvážená, Plochá grafika, Fotografie nebo Výrazné barvy. Poslední možnost pomáhá zachovat malé syté detaily.',
     'Zdrojová barva určuje, které plochy patří k sobě. Barvou filamentu změníte jejich vzhled pro tisk. Odstíny můžete přidávat, pojmenovat, mazat a ukládat do palet. K dispozici jsou i předvolby Portrét a Černá a bílá.'
    ],
    en:[
     'Let the app choose the colour count or select 2–9 shades. If the original colours fit within your limit, the app keeps their exact shades.',
     'Choose Balanced, Flat artwork, Photographs or Vivid colours. The last option helps preserve small, brightly coloured details.',
     'Edit source colours and print colours separately. Add, name or remove colours, save reusable palettes or try the portrait and black-and-white presets.'
    ]
   },
   {
    heading:{cs:'Filamenty a vlastní sady',en:'Filaments and personal sets'},
    cs:[
     'Katalog PLA a PETG filtrujte podle výrobce, materiálu a produktové řady. Použít můžete i vlastní knihovnu, pojmenovanou sadu nebo uloženou paletu.',
     'Napárujte barvy na nejbližší odstíny filamentů a zachovejte oblasti i ruční úpravy. Můžete také nechat aplikaci znovu rozdělit obrázek podle dostupných odstínů.',
     'Porovnejte původní a přiřazený odstín, jejich barevnou odchylku ΔE₀₀ a až pět alternativ. Filament můžete vybrat ručně, odstín zamknout proti přepočtu nebo obnovit původní paletu či automatické obarvení.',
     'Přidejte filamenty z katalogu nebo zadejte vlastní název a HEX kód. Položky můžete hledat, upravovat a mazat, sady kopírovat a knihovnu přenášet jako JSON.'
    ],
    en:[
     'Filter the PLA and PETG catalogue by manufacturer, material and product line. You can also use your own library, a named set or a saved palette.',
     'Match filaments while keeping the existing regions and edits, or recalculate the image using the colours available in your set.',
     'Compare the original and matched shades, their ΔE₀₀ colour difference and up to five alternatives. Pick a filament manually, lock a shade, restore the original palette or reset automatic colouring.',
     'Add catalogue filaments or enter a custom name and HEX code. Search, edit and delete entries, copy sets and transfer your library as JSON.'
    ]
   },
   {
    heading:{cs:'Ruční přebarvení',en:'Manual recolouring'},
    cs:[
     'Přebarvěte kliknutím jednu souvislou oblast nebo všechny plochy stejné barvy. Několik oblastí můžete vybrat a přiřadit jim jeden filament.',
     'Přibližte si mřížku, opravte jednotlivé pixely a náhled aktualizujte až po celé sérii oprav. Poslední zásah můžete vrátit nebo zrušit všechny ruční úpravy.'
    ],
    en:[
     'Click to recolour a connected region or every area of the same colour. Select several regions and assign them a single filament in one step.',
     'Zoom in to edit individual pixels and refresh the preview once after a batch of corrections. Undo the last change or clear all manual edits.'
    ]
   },
   {
    heading:{cs:'Rozměry, detaily a tisk',en:'Dimensions, detail and printing'},
    cs:[
     'Nastavte šířku, výšku, zachování poměru stran, tloušťku a hloubku probarvení. Vyberte barvu podkladu a rámečku z palety, šířku rámečku a orientaci obrazem nahoru nebo dolů.',
     'Zvolte standardní, geometrický nebo detailní převod. Velikost pixelu a minimální plochu ostrůvků nastavte podle trysky, ručně nebo předvolbou úrovně detailu. Obrysy lze vyhladit.',
     'Zkontrolujte rozměry, rozlišení, objem modelu i spotřebu jednotlivých materiálů. Náhled ukáže, zda se vejdete do limitu filamentů, a upozorní na detaily jemnější než průměr trysky.'
    ],
    en:[
     'Set the width, height, thickness and colour depth. Lock the aspect ratio to keep the original proportions. Pick backing and frame colours from the palette, adjust the frame width and orient the image face up or down.',
     'Choose Standard, Geometric or Detailed conversion. Set pixel size and small-island cleanup manually, derive them from nozzle size or use a detail preset. Smooth outlines if needed.',
     'Check dimensions, resolution, filament count against your limit and volume per material. The preview flags details finer than your nozzle diameter.'
    ]
   },
   {
    heading:{cs:'Projekty, export a slicery',en:'Projects, export and slicers'},
    cs:[
     'Uložte projekt .c2m s původním obrázkem, paletou, historií přebarvení i nastavením modelu a náhledu. Po otevření můžete pokračovat v úpravách.',
     'Stáhněte si náhled PNG nebo vyexportujte 3MF. Aplikace ověří geometrii a vytvoří jednu sestavu s díly pojmenovanými podle barev a HEX kódů. Stejné cílové odstíny sdílejí jeden materiál.',
     'Po potvrzení můžete 3MF předat přes Printables do EasyPrint nebo do PrusaSliceru na počítači. V EasyPrint přidejte barvy a ručně přiřaďte každému dílu materiál.',
     'Pro tisk tenkých linek zvolte ve sliceru generátor obvodových stěn Arachne a zkontrolujte náhled vrstev.'
    ],
    en:[
     'Save the original image, palette, model settings, preview preferences and recolouring history in a .c2m project. Reopen it to continue editing.',
     'Save a PNG preview or export a 3MF. The app checks the geometry and creates one assembly with parts named by colour and HEX code. Identical target colours share a material.',
     'After confirmation, send the 3MF through Printables to EasyPrint or desktop PrusaSlicer. In EasyPrint, add your colours and assign a material to each part manually.',
     'For thin lines, select the Arachne wall or perimeter generator in your slicer and check the layer preview.'
    ]
   }
  ]
 }
];

function setupReleases(){
 const key='c2m-news-read';
 const revision=releases.map(item=>item.version+'-'+item.revision).join('/');
 $('newsDot').hidden=storeGet(key,'')===revision;
 $('news').onclick=()=>{
  const list=$('releaseList');
  list.replaceChildren();
  for(const item of releases){
   const section=document.createElement('section');
   const title=document.createElement('h3');
   title.textContent='v'+item.version;
   section.append(title);
   if(item.development){
    const status=document.createElement('span');
    status.className='pill';
    status.textContent=t('developmentVersion');
    title.append(status);
   }
   if(item.date){
    const date=document.createElement('time');
    date.dateTime=item.date;
    date.textContent=new Intl.DateTimeFormat(language,{dateStyle:'long',timeZone:'UTC'}).format(new Date(item.date));
    section.append(date);
   }
   for(const group of item.groups||[item]){
    if(group.heading){
     const heading=document.createElement('h4');
     heading.textContent=group.heading[language];
     section.append(heading);
    }
    const bullets=document.createElement('ul');
    for(const line of group[language]){
     const li=document.createElement('li');
     li.textContent=line;
     bullets.append(li);
    }
    section.append(bullets);
   }
   list.append(section);
  }
  $('newsDialog').showModal();
  $('newsDialog').scrollTop=0;
  storeSet(key,revision);
  $('newsDot').hidden=true;
 };
}
