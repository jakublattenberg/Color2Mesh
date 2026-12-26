"use strict";

// Newest version first. Use cs/en lists for short notes or groups for a longer overview.
// Optional date: YYYY-MM-DD. Bump revision when updating notes.
const releases = [
 {
  version:'1.1', development:true, revision:7,
  cs:[
   'Překlopte motiv vodorovně, svisle nebo oběma směry. Potvrzený ořez, ruční přebarvení a poloměry rohů zůstanou uložené.',
   'Přidejte barvu pro ruční úpravy, rámeček nebo podklad bez změny barev obrázku. Počet barev pro automatickou detekci zůstane stejný.',
   'Ořízněte obrázek před převodem. Výřez můžete posouvat, měnit jeho velikost nebo zvolit jeden z devíti poměrů stran.',
   'Projekt uchová celý původní obrázek. Výřez můžete kdykoli upravit nebo zrušit i po opětovném otevření projektu.',
   'Zaoblete všechny rohy společně nebo každý zvlášť. Volba Maximum vytvoří ze čtverce kruh a z obdélníku kapsli. Obrys se promítne do náhledu, PNG i modelu 3MF.',
   'Vytvořte obrys modelu podle průhlednosti obrázku. Upravte práh, odsazení a vyhlazení. Zachovejte otvory nebo vyberte pouze největší objekt.',
   'Při odeslání do EasyPrint aplikace seskupí díly podle barev a předá také názvy filamentů.',
   'Přehled novinek je dostupný i offline. Tečka u tlačítka upozorní na nové informace.'
  ],
  en:[
   'Flip the artwork horizontally, vertically or both ways. The project keeps the crop, manual edits and corner radii.',
   'Add a colour for painting, framing or backing without changing the image or the detection count.',
   'Crop your image before conversion. Move and resize the selection freely or choose one of nine aspect ratios.',
   'Projects keep the full original image. Change or remove the crop at any time, even after reopening a project.',
   'Round the corners together or individually. Maximum turns a square into a circle or a rectangle into a capsule. The preview, PNG and 3MF all follow the same outline.',
   'Use image transparency to shape the model. Adjust the threshold, offset and smoothing, keep cut-outs or select just the largest object.',
   'When you send a model to EasyPrint, Color2Mesh groups parts by colour and includes filament names.',
   'Read this version history offline. A dot marks updates you have not seen yet.'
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
