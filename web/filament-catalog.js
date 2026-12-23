"use strict";

const filamentCatalog = (() => {
 const source = 'https://github.com/SimplyPrint/open-filament-database';
 const endpoint = 'https://api.openfilamentdatabase.org/json/brands/';
 const brands = ['prusament', 'bambu_lab', 'aurapol'];
 const fields = ['id', 'brand', 'name', 'material', 'line', 'hex', 'finish', 'source'];
 const color = /^#[0-9a-f]{6}$/i;
 const finishes = ['matte', 'silk', 'glossy', 'metallic', 'glitter', 'translucent',
                   'transparent', 'glow', 'marble', 'wood'];

 function record(data) {
  if (!data || typeof data.hex !== 'string' || !color.test(data.hex) ||
      typeof data.name !== 'string' || typeof data.id !== 'string') {
   throw Error('Invalid filament');
  }
  const clean = Object.fromEntries(fields.map(key => [
   key, typeof data[key] === 'string' ? data[key].trim().slice(0, key === 'source' ? 350 : 150) : ''
  ]));
  if (!clean.name || !clean.id) throw Error('Invalid filament');
  clean.hex = clean.hex.toUpperCase();
  return clean;
 }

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
   return record({id:'ofd:' + (variant.uuid || variant.id), brand:brand.name, name:variant.name,
    material:'PLA', line:line.name, hex:variant.color_hex, finish:finish.join(', '),
    source:endpoint + brand.slug + '.json'});
  });
 }

 async function download(request = fetch, slugs = brands) {
  const datasets = await Promise.all(slugs.map(async slug => {
   const response = await request(endpoint + encodeURIComponent(slug) + '.json');
   if (!response.ok) throw Error('Could not load ' + slug);
   const data = await response.json();
   if (!data.version || !data.generated_at || data.brand.slug !== slug) throw Error('Invalid catalog');
   const records = fromBrand(data);
   if (!records.length) throw Error('Empty catalog for ' + slug);
   return {version:data.version, generatedAt:data.generated_at, records};
  }));
  if (new Set(datasets.map(data => data.version)).size !== 1) throw Error('Mixed catalog versions');
  return {version:datasets[0].version, generatedAt:datasets[0].generatedAt, source, license:'MIT', brands:slugs,
   records:datasets.flatMap(data => data.records)};
 }

 function read(data) {
  if (!data || data.source !== source || data.license !== 'MIT' || !Array.isArray(data.records) ||
      typeof data.version !== 'string' || !data.records.length || data.records.length > 5000) {
   throw Error('Invalid catalog');
  }
  const records = data.records.map(record);
  if (new Set(records.map(item => item.id)).size !== records.length) throw Error('Duplicate filament ID');
  const slugs = Array.isArray(data.brands) ? data.brands : brands;
  if (!slugs.length || slugs.length > 40 || !slugs.every(slug => typeof slug === 'string' && /^[a-z0-9_-]+$/.test(slug))) {
   throw Error('Invalid brand list');
  }
  return {version:data.version, generatedAt:data.generatedAt, source, license:'MIT', brands:slugs, records};
 }

 return {source, endpoint, brands, record, download, read};
})();

if (typeof module !== 'undefined') module.exports = filamentCatalog;
