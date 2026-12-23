const fs = require('node:fs/promises');
const path = require('node:path');
const catalog = require('../web/filament-catalog.js');

async function main() {
 const slugs = process.argv.slice(2);
 const selected = [...new Set([...catalog.brands, ...slugs])];
 const snapshot = catalog.read(await catalog.download(fetch, selected));
 const destination = path.join(__dirname, '../web/data/filaments.json');
 await fs.mkdir(path.dirname(destination), {recursive:true});
 await fs.writeFile(destination, JSON.stringify(snapshot, null, 2) + '\n');
 console.log(snapshot.version, snapshot.records.length, selected.join(', '));
}

main().catch(error => {
 console.error(error);
 process.exitCode = 1;
});
