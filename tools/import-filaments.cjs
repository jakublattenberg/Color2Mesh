const fs = require('node:fs/promises');
const path = require('node:path');
const catalog = require('../web/filament-catalog.js');

const endpoint = 'https://api.openfilamentdatabase.org/json/brands/';
const color = /^#[0-9a-f]{6}$/i;
const finishes = ['matte', 'silk', 'glossy', 'metallic', 'glitter', 'translucent',
                 'transparent', 'glow', 'marble', 'wood'];

function fromBrand(data) {
 const {brand, filaments, materials, variants} = data;
 const pla = new Set(materials.filter(item => item.material === 'PLA').map(item => item.id));
 const lines = new Map(filaments.filter(item => pla.has(item.material_id) && !item.discontinued)
  .map(item => [item.id, item]));
 return variants.filter(variant => lines.has(variant.filament_id) && !variant.discontinued &&
  color.test(variant.color_hex) && !(variant.color_hexes?.length > 1)).map(variant => {
  const line = lines.get(variant.filament_id);
  const finish = finishes.filter(value => variant.traits?.[value] ||
   (line.name + ' ' + variant.name).toLowerCase().split(/[^a-z]+/).includes(value));
  if (/\b(sparkle|galaxy)\b/i.test(line.name + ' ' + variant.name) && !finish.includes('glitter')) finish.push('glitter');
  return catalog.record({id:'ofd:' + (variant.uuid || variant.id), brand:brand.name, name:variant.name,
   material:'PLA', line:line.name, hex:variant.color_hex, finish:finish.join(', '),
   source:endpoint + brand.slug + '.json'});
 });
}

async function download(slugs) {
 const datasets = await Promise.all(slugs.map(async slug => {
  const response = await fetch(endpoint + encodeURIComponent(slug) + '.json');
  if (!response.ok) throw Error('Could not load ' + slug);
  const data = await response.json();
  if (!data.version || !data.generated_at || data.brand.slug !== slug) throw Error('Invalid catalog');
  const records = fromBrand(data);
  if (!records.length) throw Error('Empty catalog for ' + slug);
  return {version:data.version, generatedAt:data.generated_at, records};
 }));
 if (new Set(datasets.map(data => data.version)).size !== 1) throw Error('Mixed catalog versions');
 return {version:datasets[0].version, generatedAt:datasets[0].generatedAt, source:catalog.source, license:'MIT',
  brands:slugs, records:datasets.flatMap(data => data.records)};
}

async function main() {
 const slugs = process.argv.slice(2);
 const selected = [...new Set([...catalog.brands, ...slugs])];
 const snapshot = catalog.read(await download(selected));
 const destination = path.join(__dirname, '../web/data/filaments.json');
 await fs.mkdir(path.dirname(destination), {recursive:true});
 await fs.writeFile(destination, JSON.stringify(snapshot, null, 2) + '\n');
 console.log(snapshot.version, snapshot.records.length, selected.join(', '));
}

main().catch(error => {
 console.error(error);
 process.exitCode = 1;
});
