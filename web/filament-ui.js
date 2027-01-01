"use strict";

const filamentUI = (() => {
 const libraryKey = 'c2m-filament-library';
 const activeSetKey = 'c2m-filament-set';
 const formFields = {name:'libraryName', hex:'libraryHex', brand:'libraryBrand',
  material:'libraryMaterial', line:'libraryLine', finish:'libraryFinish'};
 const facets = {filamentBrands:'brand', filamentMaterials:'material', filamentLines:'line'};
 let catalog, library, editing, working = false;
 let rankKey, ranks, rankTimer;

 const selected = id => [...$(id).selectedOptions].map(option => option.value);
 const name = item => [item.brand, item.line, item.name, item.hex].filter(Boolean).join(' · ');
 const search = (item, term) => [name(item), item.material, item.finish].join(' ').toLocaleLowerCase().includes(term);
 const label = item => new Option(name(item), item.id);
 const newId = () => 'own:' + crypto.randomUUID();
 const paletteSource = palette => 'palette:' + palette.id;

 function options(id, choices) {
  const control = $(id);
  const before = selected(id);
  control.replaceChildren(...choices);
  if (control.multiple) {
   for (const option of choices) option.selected = before.includes(option.value);
  } else if (choices.some(option => option.value === before[0])) {
   control.value = before[0];
  }
 }

 function status(id, key, ...values) {
  if (state.closing) return;
  if (id === 'filamentStatus' || id === 'filamentCapacity') $(id).hidden = !key;
  if (key) showMessage(id, key, ...values);
  else {liveMessages.delete(id); $(id).textContent = ''}
 }

 function readLibrary(data) {
  if (data?.version !== 1 || !Array.isArray(data.records) || !Array.isArray(data.sets) ||
      data.records.length > 2000 || data.sets.length > 200) throw Error('Invalid library');
  const records = data.records.map(filamentCatalog.record);
  const ids = new Set(records.map(item => item.id));
  if (ids.size !== records.length) throw Error('Duplicate filament ID');
  const sets = data.sets.map(set => {
   if (!set || typeof set.id !== 'string' || !set.id.trim() || set.id.length > 150 ||
       typeof set.name !== 'string' || !set.name.trim() || !Array.isArray(set.members) ||
       set.members.length > records.length || !set.members.every(id => ids.has(id))) {
    throw Error('Invalid set');
   }
   return {id:set.id, name:set.name.trim().slice(0, 100), members:[...new Set(set.members)]};
  });
  if (new Set(sets.map(set => set.id)).size !== sets.length) throw Error('Duplicate set ID');
  return {version:1, records, sets};
 }

 function saveLibrary(next) {
  try {
   const checked = readLibrary(next);
   localStorage.setItem(libraryKey, JSON.stringify(checked));
   library = checked;
   refreshLibrary();
   refreshFilters();
   status('libraryStatus', 'filamentLibrarySaved');
   return true;
  } catch {
   status('libraryStatus', 'filamentLibraryError');
   return false;
  }
 }

 function modeRecords() {
  if ($('filamentMode').value === 'catalog') return catalog?.records || [];
  if ($('filamentMode').value === 'auto' || !library) return [];
  const source = $('filamentSet').value;
  const palette = state.custom.find(item => paletteSource(item) === source);
  if (palette) {
   return palette.colors.map(({color,name}) => filamentCatalog.record({
    id:source + ':' + color, name:typeof name === 'string' && name.trim() ? name : color, hex:color
   }));
  }
  const set = library.sets.find(item => item.id === source);
  if (!set) return library.records;
  const ids = new Set(set.members);
  return library.records.filter(item => ids.has(item.id));
 }

 function candidates() {
  const restrictions = Object.entries(facets).map(([id, field]) => [field, selected(id)]);
  return modeRecords().filter(item => restrictions.every(([field, values]) => !values.length ||
   values.includes(item[field] || '-')));
 }

 function assignmentOptions() {
  const records = new Map();
  for (const item of candidates()) if (!records.has(item.hex)) records.set(item.hex, item);
  const locked = state.rows.filter(row => row.locked);
  const fixedTargets = new Set(locked.map(row => row.target));
  const fixedSources = new Set(locked.map(row => row.source));
  const matched = new Set(state.rows.map(row => row.target)).size - fixedTargets.size;
  const usable = [...records.keys()].filter(color => !fixedTargets.has(color));
  const adaptSlots = fixedTargets.size + usable.filter(color => !fixedSources.has(color)).length;
  const maxColors = Math.min(adaptSlots, 9 - (locked.length - fixedTargets.size));
  return {records, locked, fixedTargets, matched, matchSlots:usable.length, maxColors};
 }

 function refreshFacetOptions(id, records) {
  const field = facets[id];
  const values = [...new Set(records.map(item => item[field] || '-'))].sort((a,b) => a.localeCompare(b, language));
  options(id, values.map(value => new Option(value === '-' ? t('filamentUnspecified') : value, value)));
 }

 function filterFacet(records, id) {
  const values = selected(id);
  return values.length ? records.filter(item => values.includes(item[facets[id]] || '-')) : records;
 }

 function refreshFilters() {
  if (!library || state.closing) return;
  options('filamentSet', [new Option(t('allMyFilaments'), ''), ...library.sets.map(set => new Option(set.name, set.id)),
   ...state.custom.map(palette => new Option(t('detectionSavedPalette', palette.name), paletteSource(palette)))]);
  const records = modeRecords();
  refreshFacetOptions('filamentBrands', records);
  const manufacturerRecords = filterFacet(records, 'filamentBrands');
  refreshFacetOptions('filamentMaterials', manufacturerRecords);
  refreshFacetOptions('filamentLines', filterFacet(manufacturerRecords, 'filamentMaterials'));
  const mode = $('filamentMode').value;
  $('filamentOptions').hidden = mode === 'auto';
  $('filamentSetFilter').hidden = mode !== 'library';
  const contents = $('filamentSetContents');
  contents.hidden = mode !== 'library' || !$('filamentSet').value;
  contents.replaceChildren();
  if (!contents.hidden) {
   if (!records.length) {
    const empty = document.createElement('li');
    empty.textContent = t('emptyFilamentSet');
    contents.append(empty);
   }
   for (const item of records) {
    const entry = document.createElement('li');
    entry.append(colorChip(item.hex), [item.brand, item.name, item.hex].filter(Boolean).join(' · '));
    contents.append(entry);
   }
  }
  const available = candidates();
  status('filamentAvailability', 'filamentsAvailable', available.length, new Set(available.map(item => item.hex)).size);
  sync();
  renderMatches();
 }

 function refreshLibrary() {
  if (state.closing) return;
  const term = $('catalogSearch').value.trim().toLocaleLowerCase();
  const catalogMatches = (catalog?.records || []).filter(item => search(item, term));
  options('catalogFilament', [new Option(t('chooseFilament'), ''), ...catalogMatches.map(label)]);
  $('addCatalogFilament').disabled = !$('catalogFilament').value;
  const sets = library.sets.map(set => new Option(set.name, set.id));
  options('librarySetFilter', [new Option(t('allMyFilaments'), ''), ...sets]);
  options('manageFilamentSet', [new Option(t('newFilamentSet'), ''), ...library.sets.map(set => new Option(set.name, set.id))]);
  const query = $('librarySearch').value.trim().toLocaleLowerCase();
  const members = library.sets.find(set => set.id === $('librarySetFilter').value)?.members;
  $('librarySetHint').hidden = !members;
  options('libraryList', library.records.filter(item => (!members || members.includes(item.id)) && search(item, query)).map(label));
  renderSetMembers();
  $('editLibraryFilament').disabled = selected('libraryList').length !== 1;
  $('deleteLibraryFilament').disabled = !selected('libraryList').length;
  $('deleteFilamentSet').disabled = !$('manageFilamentSet').value;
  $('copyFilamentSet').disabled = !$('manageFilamentSet').value;
 }

 const checkedMembers = () => [...$('filamentSetMembers').querySelectorAll('input:checked')].map(input => input.value);

 function renderSetMembers(members = checkedMembers()) {
  const ids = new Set(members);
  const root = $('filamentSetMembers');
  const scroll = root.scrollTop;
  root.replaceChildren(...library.records.map(item => {
   const entry = document.createElement('label');
   entry.className = 'check';
   const checkbox = document.createElement('input');
   checkbox.type = 'checkbox';
   checkbox.value = item.id;
   checkbox.checked = ids.has(item.id);
   entry.append(checkbox, colorChip(item.hex), name(item));
   return entry;
  }));
  if (!library.records.length) root.textContent = t('emptyFilamentLibrary');
  root.scrollTop = scroll;
 }

 function fillSet() {
  const set = library.sets.find(item => item.id === $('manageFilamentSet').value);
  $('filamentSetName').value = set?.name || '';
  renderSetMembers(set?.members || []);
  $('deleteFilamentSet').disabled = !set;
  $('copyFilamentSet').disabled = !set;
 }

 function addLibraryFilament(item) {
  const already = library.records.some(record => record.id === item.id);
  const set = library.sets.find(entry => entry.id === $('librarySetFilter').value);
  if (already && (!set || set.members.includes(item.id))) {
   status('libraryStatus', 'filamentAlreadyAdded');
   return false;
  }
  const records = already ? library.records : [...library.records, item];
  const sets = set ? library.sets.map(entry => entry.id === set.id ?
   {...entry, members:[...entry.members, item.id]} : entry) : library.sets;
  if (!saveLibrary({...library, records, sets})) return false;
  if (set?.id === $('manageFilamentSet').value) renderSetMembers([...checkedMembers(), item.id]);
  return true;
 }

 function editForm(item) {
  editing = item;
  for (const [key, id] of Object.entries(formFields)) $(id).value = item?.[key] || (key === 'material' ? 'PLA' : '');
  const text = item ? 'saveFilamentEdit' : 'addOwnFilament';
  const button = $('saveLibraryFilament');
  const label = button.querySelector('span');
  label.dataset.i18n = text;
  label.textContent = t(text);
  button.querySelector('use').setAttribute('href',item?'#icon-save':'#icon-plus');
  $('cancelLibraryEdit').hidden = !item;
 }

 async function importLibrary(file) {
  try {
   if (!file || file.size > 2 * 1024 * 1024) throw Error('Invalid library size');
   const incoming = readLibrary(JSON.parse(await file.text()));
   if (state.closing) return;
   const combined = {...library};
   for (const key of ['records', 'sets']) {
    const items = new Map(library[key].map(item => [item.id, item]));
    for (const item of incoming[key]) items.set(item.id, item);
    combined[key] = [...items.values()];
   }
   if (saveLibrary(combined)) {editForm(); fillSet()}
  } catch {
   status('libraryStatus', 'filamentLibraryError');
  }
 }

 async function loadCatalog() {
  try {
   const response = await fetch('web/data/filaments.json');
   if (!response.ok) throw Error('Catalog unavailable');
   catalog = filamentCatalog.read(await response.json());
   if (state.closing) return;
   status('filamentCatalogStatus', 'filamentCatalogLoaded', catalog.version, catalog.records.length);
   refreshLibrary();
   refreshFilters();
  } catch {
   status('filamentCatalogStatus', 'filamentCatalogError');
  }
 }

 function sync() {
  if (!library || state.closing) return;
  const busy = working || state.loading || state.detecting || state.painting || state.exporting;
  const blocked = busy || !state.source;
  const automatic = $('filamentMode').value === 'auto';
  $('detectionOptions').hidden = !automatic;
  $('detectionMode').disabled = !!busy;
  for (const id of ['rareStrength','noiseGuard','resetVivid']) $(id).disabled = !!busy;
  const {records, maxColors, matched, matchSlots} = assignmentOptions();
  const available = records.size > 0;
  const count = targetColorCount();
  const canPreserve = !automatic && !!state.source &&
   ($('count').value === 'auto' || count === new Set(state.rows.filter(row=>!row.manual).map(row=>row.target)).size);
  $('preserveRegionsOption').hidden = !canPreserve;
  $('preserveRegions').disabled = blocked;
  $('detectColors').disabled = blocked || (!automatic && !available);
  $('count').disabled = blocked;
  $('resetColoring').disabled = blocked;
  $('filamentMode').disabled = !!busy;
  $('restoreFilamentPalette').disabled = blocked || !state.filamentBaseline;
  if (automatic) status('filamentCapacity');
  else if (!state.source) status('filamentCapacity', 'filamentSourceNeeded');
  else if (!available) status('filamentCapacity', 'filamentNoCandidates');
  else if (canPreserve && $('preserveRegions').checked) {
   if (matched > matchSlots) status('filamentCapacity', 'filamentMatchShortage', matched, matchSlots);
   else status('filamentCapacity');
  }
  else if (maxColors < 2) status('filamentCapacity', 'filamentAdaptNeedsTwo');
  else if (maxColors < count) status('filamentCapacity', 'filamentCapacityHint', count, maxColors);
  else status('filamentCapacity');
 }

 function remapEdits(edits, mapping) {
  // Close each chain into a permutation. A previously absent color must remain
  // absent, even when its old HEX is now assigned to an active material.
  const targets = new Set(mapping.values());
  for (const first of mapping.keys()) {
   if (targets.has(first)) continue;
   let last = mapping.get(first);
   while (mapping.has(last)) last = mapping.get(last);
   mapping.set(last, first);
  }
  return mapEditColors(edits, color => mapping.get(color) || color);
 }

 function baseline() {
  state.filamentBaseline ??= {palette:structuredClone(state.rows), edits:structuredClone(editsForPreview()),
   distance:state.paletteDistance, adapted:false};
 }

 function updateRows(rows, edits) {
  clearPixelDraft();
  state.rows = rows;
  state.edits = edits;
  state.mode = 'processed';
  paletteRows();
  markDirty();
  return updatePreview();
 }

 function replaceTargets(rows) {
  baseline();
  const mapping = new Map(state.rows.map((row,i) => [row.target, rows[i].target]));
  for (const key of Object.keys(paletteColorFields)) state[key] = mapping.get(state[key]) || state[key];
  return updateRows(rows, remapEdits(editsForPreview(), mapping));
 }

 function originalEdits(previous) {
  const rows = state.rows;
  const original = previous.palette;
  const sameSources = rows.length === original.length && rows.every((row,i) => (row.manual && original[i].manual) || row.source === original[i].source);
  const mapping = new Map(rows.map((row,i) => [row.target, original[i]?.target]));
  const inverse = new Map(original.map((row,i) => [row.target, rows[i]?.target]));
  const sameGroups = rows.every((row,i) => mapping.get(row.target) === original[i]?.target) &&
   original.every((row,i) => inverse.get(row.target) === rows[i]?.target);
  return !previous.adapted && sameSources && sameGroups ?
   remapEdits(editsForPreview(), mapping) : previous.edits;
 }

 function assigned(row, item) {
  return {...row, target:item.hex, name:[item.brand, item.name].filter(Boolean).join(' · ').slice(0, 70), filament:item};
 }

 async function autoAssign(action) {
  if (working || state.detecting || !state.source) return;
  const rows = state.rows;
  const {records, locked, fixedTargets, matched, matchSlots, maxColors} = assignmentOptions();
  const requested = targetColorCount();
  const adapting = action === 'adapt';
  if (!adapting && !matched) {
   status('filamentStatus', 'filamentAllLocked');
   return;
  }
  if (!adapting && matched > matchSlots) {
   status('filamentStatus', 'filamentMatchShortage', matched, matchSlots);
   return;
  }
  if (adapting && requested < fixedTargets.size) {
   status('filamentStatus', 'filamentLocks');
   return;
  }
  if (adapting && maxColors < 2) {
   status('filamentStatus', 'filamentAdaptNeedsTwo');
   return;
  }
  const body = {action, candidates:[...records.keys()], source:rows.map(row => row.source),
   target:rows.map(row => row.target), locked:rows.map(row => !!row.locked), sourceId:state.source.id, crop:state.source.crop};
  if (adapting) {
   body.shape = currentSettings();
   body.count = Math.min(requested, maxColors);
   body.fixed = locked;
  }
  const revision = state.rev;
  const selection = candidates().map(item => item.id).join('\n');
  working = true;
  sync();
  status('filamentStatus', 'filamentMatching');
  try {
   const {colors} = await api('filaments', body);
   if (state.closing) return;
   if (state.rev !== revision || state.detecting || selection !== candidates().map(item => item.id).join('\n') ||
       requested !== targetColorCount()) {
    status('filamentStatus', 'filamentSettingsChanged');
    return;
   }
   const before = state.preview?.image;
   let preview;
   let changedColors = 0;
   if (!adapting) {
    setColorCount($('count').value);
    changedColors = new Set(rows.filter((row,index) => row.target !== colors[index]).map(row => row.target)).size;
    preview = replaceTargets(rows.map((row,index) => fixedTargets.has(row.target) ? row :
     assigned(row, records.get(colors[index]))));
   } else {
    baseline();
    state.filamentBaseline.edits = originalEdits(state.filamentBaseline);
    state.filamentBaseline.adapted = true;
    state.paletteDistance = 'ciede2000';
    const remaining = colors.map(color => assigned({source:color}, records.get(color)));
    const updated = [];
    for (const row of rows) {
     if (row.locked) updated.push(activateRow(row));
     else if (remaining.length) updated.push(remaining.shift());
    }
    setColorCount($('count').value);
    preview = updateRows([...updated, ...remaining], []);
   }
   setAppliedPreset('');
   if (!await preview) {
    status('filamentStatus', 'filamentPreviewPending');
    return;
   }
   if (adapting && body.count < requested) status('filamentStatus', 'filamentAdaptedToAvailable', requested, body.count);
   else if (state.preview.image === before) status('filamentStatus', 'filamentPreviewSame');
   else if (adapting) status('filamentStatus', 'filamentAdapted');
   else status('filamentStatus', 'filamentMatchedCount', changedColors);
  } catch (error) {
   if (!state.closing) status('filamentStatus', error);
  } finally {
   working = false;
   sync();
  }
 }

 function manualAssign(index, item) {
  const row = state.rows[index];
  if (working || state.exporting || state.painting || state.loading || state.detecting || row.locked) return;
  if (state.rows.some(other => other.target === item.hex && other.target !== row.target)) {
   status('filamentStatus', 'filamentOccupied', item.hex);
   return;
  }
  if (state.rows.some(other => other.target === row.target && other.locked)) {
   status('filamentStatus', 'filamentGroupLocked');
   return;
  }
  if (row.manual && !hasReferences(row.target) && !state.rows.some(other=>other!==row&&other.target===row.target)) {
   baseline();
   Object.assign(row, assigned(row,item));
   paletteRows();
   paletteOnly();
  } else {
   replaceTargets(state.rows.map(other => other.target === row.target ? assigned(other, item) : other));
  }
  setAppliedPreset('');
  status('filamentStatus', 'filamentMatched');
 }

 function restorePalette() {
  const previous = state.filamentBaseline;
  if (!previous) return;
  const edits = originalEdits(previous);
  for (const key of Object.keys(paletteColorFields)) {
   const row = state.rows.find(row=>row.target===state[key]);
   state[key] = previous.palette.find(previousRow=>previousRow.source===row?.source)?.target || state[key];
  }
  const restoredCount = previous.palette.filter(row=>!row.manual).length;
  if ($('count').value !== 'auto' && restoredCount >= 2) setColorCount(String(restoredCount));
  state.filamentBaseline = null;
  state.paletteDistance = previous.distance;
  updateRows(previous.palette, edits);
  status('filamentStatus', 'filamentRestored');
 }

 function colorChip(color) {
  const chip = document.createElement('i');
  chip.className = 'chip-color';
  chip.style.background = color;
  return chip;
 }

 function swatch(color) {
  const element = document.createElement('span');
  element.className = 'filament-swatch';
  element.append(colorChip(color), color);
  return element;
 }

 function renderMatches() {
  if (!library || state.closing) return;
  const root = $('filamentMatches');
  if (!$('filamentPanel').open || ($('filamentMode').value === 'auto' &&
      !state.rows.some(row => row.filament || row.locked))) {root.replaceChildren(); return}
  const available = candidates();
  const all = [...new Map([...(catalog?.records || []), ...library.records].map(item => [item.id,item])).values()];
  const colors = [...new Set([...available.map(item => item.hex), ...state.rows.map(row => row.target)])];
  const source = state.rows.map(row => row.source);
  const key = JSON.stringify([source, colors]);
  if (key !== rankKey && source.length) {
   rankKey = key;
   ranks = null;
   clearTimeout(rankTimer);
   rankTimer = setTimeout(async () => {
    if (state.closing) return;
    try {
     const result = await api('filaments', {action:'rank', candidates:colors, source});
     if (state.closing || rankKey !== key) return;
     ranks = result.distances.map(values => new Map(colors.map((hex,i) => [hex, values[i]])));
     renderMatches();
    } catch (error) {
     if (!state.closing && rankKey === key) {rankKey = null; status('filamentStatus', error)}
    }
   }, 0);
  }
  const expanded = [...root.children].map(element => element.open);
  root.replaceChildren(...state.rows.map((row, i) => {
   const details = document.createElement('details');
   details.open = !!expanded[i];
   const summary = document.createElement('summary');
   const original = state.filamentBaseline?.adapted ? row.source : state.filamentBaseline?.palette[i]?.source || row.source;
   const delta = ranks?.[i]?.get(row.target);
   summary.append(swatch(original), uiIcon('arrow-right'), swatch(row.target), ' ', delta == null ? '' : 'ΔE₀₀ ' + num(delta));
   const product = document.createElement('p');
   product.className = 'hint';
   product.textContent = row.filament ? name(row.filament) + (row.filament.finish ? ' · ' + row.filament.finish : '') :
    t('noFilamentAssignment');
   const lock = document.createElement('label');
   lock.className = 'check';
   const checkbox = document.createElement('input');
   checkbox.type = 'checkbox';
   checkbox.checked = !!row.locked;
   checkbox.onchange = () => {
    if (working || state.loading || state.detecting || state.painting || state.exporting) {checkbox.checked=!!row.locked;return}
    row.locked=checkbox.checked;
    paletteRows();
   };
   lock.append(checkbox, ' ' + t('filamentLock'));
   const select = document.createElement('select');
   select.setAttribute('aria-label', t('chooseFilament'));
   const filter = document.createElement('input');
   filter.type = 'search';
   filter.placeholder = t('findFilament');
   filter.setAttribute('aria-label', t('findFilament'));
   const closest = ranks ? [...available].sort((a,b) => ranks[i].get(a.hex) - ranks[i].get(b.hex)).slice(0,5) : [];
   const best = document.createElement('optgroup');
   best.label = t('filamentAlternatives');
   const complete = document.createElement('optgroup');
   complete.label = t('allAvailableFilaments');
   const occupied = new Set(state.rows.map(entry => entry.target));
   occupied.delete(row.target);
   const choice = (item, description) => {
    const option = new Option(description, item.id);
    option.disabled = occupied.has(item.hex);
    return option;
   };
   best.append(...closest.map(item => choice(item, name(item) + ' · ΔE₀₀ ' + num(ranks[i].get(item.hex)))));
   function searchChoices() {
    const query = filter.value.trim().toLocaleLowerCase();
    complete.replaceChildren(...all.filter(item => search(item, query)).map(item => choice(item, name(item))));
   }
   filter.oninput = searchChoices;
   searchChoices();
   select.append(new Option(t('chooseFilament'), ''), best, complete);
   select.disabled = filter.disabled = !!row.locked;
   checkbox.addEventListener('change', () => {select.disabled = filter.disabled = !!row.locked});
   select.onchange = () => {
    const item = all.find(entry => entry.id === select.value);
    if (item) manualAssign(i, item);
    select.value = '';
   };
   details.append(summary, product, lock, filter, select);
   return details;
  }));
 }

 function clearFilters() {
  for (const id of Object.keys(facets)) $(id).selectedIndex = -1;
 }

 function setMode(value) {
  $('filamentMode').value = value;
  $('filamentPanel').open = value !== 'auto';
  clearFilters();
  status('filamentStatus');
  refreshFilters();
  if (value === 'catalog' && [...$('filamentMaterials').options].some(option => option.value === 'PLA')) {
   $('filamentMaterials').value = 'PLA';
   refreshFilters();
  }
 }

 function restoreSet(id) {
  const set = library.sets.some(entry => entry.id === id) ? id : '';
  $('filamentSet').value = set || (state.custom.some(palette => paletteSource(palette) === id) ? id : '');
  $('librarySetFilter').value = set;
  $('manageFilamentSet').value = set;
  clearFilters();
  refreshFilters();
  refreshLibrary();
  fillSet();
 }

 function start() {
  const empty = {version:1, records:[], sets:[]};
  try {library = readLibrary(storeGet(libraryKey, empty))} catch {library = empty; status('libraryStatus', 'filamentLibraryError')}
  $('filamentMode').onchange = () => setMode($('filamentMode').value);
  $('filamentSet').onchange = () => {
   const id=$('filamentSet').value;
   storeSet(activeSetKey,id);
   restoreSet(id);
  };
  for (const id of Object.keys(facets)) $(id).onchange = refreshFilters;
  $('clearFilamentFilters').onclick = () => {clearFilters(); refreshFilters()};
  $('openFilamentLibrary').onclick = () => $('filamentLibraryDialog').showModal();
  $('detectColors').onclick = () => $('filamentMode').value === 'auto' ? detectPalette($('count').value) :
   autoAssign(!$('preserveRegionsOption').hidden && $('preserveRegions').checked ? 'match' : 'adapt');
  $('preserveRegions').onchange = sync;
  $('resetColoring').onclick = async () => {
   if (await detectPalette('auto', {reset:true})) status('filamentStatus', 'coloringReset');
  };
  $('filamentPanel').ontoggle = renderMatches;
  $('restoreFilamentPalette').onclick = restorePalette;
  $('catalogSearch').oninput = $('librarySearch').oninput = $('librarySetFilter').onchange = refreshLibrary;
  $('catalogFilament').onchange = () => {$('addCatalogFilament').disabled = !$('catalogFilament').value};
  $('libraryList').onchange = () => {
   const count = selected('libraryList').length;
   $('editLibraryFilament').disabled = count !== 1;
   $('deleteLibraryFilament').disabled = count === 0;
  };
  $('addCatalogFilament').onclick = () => {
   const item = catalog?.records.find(record => record.id === $('catalogFilament').value);
   if (item) addLibraryFilament(item);
  };
  $('editLibraryFilament').onclick = () => {
   const item = library.records.find(record => record.id === selected('libraryList')[0]);
   if (item) {editForm(item); $('libraryName').focus()}
  };
  $('cancelLibraryEdit').onclick = () => editForm();
  $('deleteLibraryFilament').onclick = () => {
   const ids = new Set(selected('libraryList'));
   if (saveLibrary({...library, records:library.records.filter(item => !ids.has(item.id)),
    sets:library.sets.map(set => ({...set, members:set.members.filter(id => !ids.has(id))}))})) {
    if (ids.has(editing?.id)) editForm();
    fillSet();
   }
  };
  $('filamentForm').onsubmit = event => {
   event.preventDefault();
   const fields = Object.fromEntries(Object.entries(formFields).map(([key,id]) => [key, $(id).value]));
   try {
    const item = filamentCatalog.record({...editing, ...fields, id:editing?.id || newId()});
    const saved = editing ? saveLibrary({...library, records:library.records.map(entry => entry.id === item.id ? item : entry)}) :
     addLibraryFilament(item);
    if (saved) editForm();
   } catch {status('libraryStatus', 'invalidFilamentData')}
  };
  $('manageFilamentSet').onchange = fillSet;
  $('newFilamentSet').onclick = () => {
   $('manageFilamentSet').value = '';
   fillSet();
   $('filamentSetName').focus();
  };
  $('copyFilamentSet').onclick = () => {
   const members = checkedMembers();
   $('newFilamentSet').click();
   renderSetMembers(members);
  };
  $('saveFilamentSet').onclick = () => {
   const id = $('manageFilamentSet').value || newId();
   const set = {id, name:$('filamentSetName').value, members:checkedMembers()};
   const sets = library.sets.some(item => item.id === id) ? library.sets.map(item => item.id === id ? set : item) :
    [...library.sets, set];
   if (!set.name.trim()) {status('libraryStatus', 'filamentSetNameRequired'); return}
   if (saveLibrary({...library, sets})) {
    storeSet(activeSetKey,id);
    restoreSet(id);
   }
  };
  $('deleteFilamentSet').onclick = () => {
   const id = $('manageFilamentSet').value;
   if (saveLibrary({...library, sets:library.sets.filter(set => set.id !== id)})) {
    if (storeGet(activeSetKey,'')===id) storeSet(activeSetKey,'');
    fillSet();
   }
  };
  $('importLibrary').onclick = () => $('filamentLibraryFile').click();
  $('filamentLibraryFile').onchange = () => {
   const file = $('filamentLibraryFile').files[0];
   if (file) importLibrary(file);
   $('filamentLibraryFile').value = '';
  };
  $('exportLibrary').onclick = () => downloadBlob(new Blob([JSON.stringify(library, null, 2) + '\n'],
   {type:'application/json'}), 'Color2Mesh-filaments.local.json');
  window.addEventListener('storage',event => {
   if (event.key !== libraryKey || state.closing) return;
   try {
    library = event.newValue ? readLibrary(JSON.parse(event.newValue)) : empty;
    refreshLibrary();
    refreshFilters();
    fillSet();
   } catch {status('libraryStatus', 'filamentLibraryError')}
  });
  refreshLibrary();
  refreshFilters();
  restoreSet(storeGet(activeSetKey,''));
  loadCatalog();
 }

 function refreshLanguage() {
  if (!library) return;
  refreshLibrary();
  refreshFilters();
 }

 return {start, sync, renderMatches, refreshLanguage, restoreSet, setMode};
})();
