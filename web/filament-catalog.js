"use strict";

const filamentCatalog = (() => {
 const source = 'https://github.com/SimplyPrint/open-filament-database';
 const brands = [
  'prusament', 'bambu_lab', 'aurapol', 'anycubic', 'elegoo', 'snapmaker',
  'creality', 'sunlu', 'polymaker', 'esun_3d', 'fiberlogy', 'panchroma'
 ];
 const fields = ['id', 'brand', 'name', 'material', 'line', 'hex', 'finish', 'source'];
 const color = /^#[0-9a-f]{6}$/i;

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

 return {source, brands, record, read};
})();

if (typeof module !== 'undefined') module.exports = filamentCatalog;
