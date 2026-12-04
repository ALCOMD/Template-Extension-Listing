import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'esbuild';

const [directory] = process.argv.slice(2);
if (process.argv.length !== 3 || !directory) {
    throw new Error('Usage: npm run build:material -- <output-directory>');
}

const root = fileURLToPath(new URL('..', import.meta.url));
const output = resolve(directory);
const result = await build({
    absWorkingDir: root,
    entryPoints: ['site/material.js'],
    outfile: join(output, 'material.js'),
    bundle: true,
    format: 'esm',
    minify: true,
    write: false,
    metafile: true,
    banner: { js: '/*! Third-party licenses: material-licenses.txt */' },
});

const packageDirectories = new Set();
for (const path of Object.keys(result.metafile.inputs)) {
    const directory = path.match(/^(.*node_modules\/(?:@[^/]+\/)?[^/]+)/)?.[1];
    if (directory) packageDirectories.add(directory);
}

const notices = [];
for (const directory of [...packageDirectories].sort()) {
    const path = join(root, directory);
    const { name, version } = JSON.parse(await readFile(join(path, 'package.json'), 'utf8'));
    const files = (await readdir(path)).filter(file => /^(?:licen[sc]e|notice|copyrightnotice)(?:\.(?:md|txt))?$/i.test(file));
    if (!files.length) throw new Error(`Missing license for ${name}`);
    for (const file of files.sort()) {
        notices.push(`${name} ${version} — ${file}\n\n${await readFile(join(path, file), 'utf8')}`);
    }
}

await mkdir(output, { recursive: true });
await writeFile(join(output, 'material-licenses.txt'), notices.join('\n\n'));
await writeFile(join(output, 'material.js'), result.outputFiles[0].contents);
