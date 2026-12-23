const fs = require('node:fs/promises');
const path = require('node:path');
const zlib = require('node:zlib');
const catalog = require('../web/filament-catalog.js');

const endpoint = 'https://api.openfilamentdatabase.org/json/brands/';
const color = /^#[0-9a-f]{6}$/i;
const finishes = ['matte', 'silk', 'glossy', 'metallic', 'glitter', 'translucent',
                 'transparent', 'glow', 'marble', 'wood'];

function fromBrand(data) {
 const {brand, filaments, materials, variants} = data;
 const supported = new Map(materials.filter(item => ['PLA','PETG'].includes(item.material))
  .map(item => [item.id,item.material]));
 const lines = new Map(filaments.filter(item => supported.has(item.material_id) && !item.discontinued)
  .map(item => [item.id, item]));
 return variants.filter(variant => lines.has(variant.filament_id) && !variant.discontinued &&
  color.test(variant.color_hex) && !(variant.color_hexes?.length > 1)).map(variant => {
  const line = lines.get(variant.filament_id);
  const finish = finishes.filter(value => variant.traits?.[value] ||
   (line.name + ' ' + variant.name).toLowerCase().split(/[^a-z]+/).includes(value));
  if (/\b(sparkle|galaxy)\b/i.test(line.name + ' ' + variant.name) && !finish.includes('glitter')) finish.push('glitter');
  return catalog.record({id:'ofd:' + (variant.uuid || variant.id), brand:brand.name, name:variant.name,
   material:supported.get(line.material_id), line:line.name, hex:variant.color_hex, finish:finish.join(', '),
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
 const snapshotFlag = slugs.indexOf('--snapshot');
 const snapshotFile = snapshotFlag < 0 ? null : slugs.splice(snapshotFlag, 2)[1];
 if (snapshotFlag >= 0 && !snapshotFile) throw Error('Provide a bulk JSON or JSON.gz file after --snapshot');
 const selected = [...new Set([...catalog.brands, ...slugs])];
 const snapshot = catalog.read(snapshotFile ? await readSnapshot(snapshotFile, selected) : await download(selected));
 const destination = path.join(__dirname, '../web/data/filaments.json');
 const previous = await fs.readFile(destination, 'utf8').catch(error => {
  if (error.code !== 'ENOENT') throw error;
  return '{"records":[]}';
 });
 const positions = new Map(JSON.parse(previous).records.map((item, index) => [item.id,index]));
 const position = item => positions.get(item.id) ?? Number.MAX_SAFE_INTEGER;
 snapshot.records.sort((a,b) => position(a)-position(b));
 await fs.mkdir(path.dirname(destination), {recursive:true});
 await fs.writeFile(destination, JSON.stringify(snapshot, null, 2) + '\n');
 console.log(snapshot.version, snapshot.records.length, selected.join(', '));
}

async function readSnapshot(file, brands) {
 const raw = await fs.readFile(file);
 const data = JSON.parse(file.endsWith('.gz') ? zlib.gunzipSync(raw) : raw);
 if (data.license !== 'MIT') throw Error('Unexpected upstream data license');
 const records = brands.flatMap(slug => {
  const brand = data.brands.find(item => item.slug === slug);
  if (!brand) throw Error('Missing brand ' + slug);
  const records = fromBrand({...data, brand, materials:data.materials.filter(item => item.brand_id === brand.id)});
  if (!records.length) throw Error('Empty catalog for ' + slug);
  return records;
 });
 return {version:data.version, generatedAt:data.generated_at, source:catalog.source, license:'MIT', brands, records};
}

main().catch(error => {
 console.error(error);
 process.exitCode = 1;
});
