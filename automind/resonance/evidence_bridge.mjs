import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const { HereEvidenceMemory } = require('../../sources/here-evidence-memory/dist/index.js');
const input = JSON.parse(readFileSync(0, 'utf8'));
const memory = new HereEvidenceMemory(input.options);
const result = memory.retrieve(input.sources, input.options);
console.log(JSON.stringify(result));
