import { createPublicKey, verify } from 'node:crypto';
import { readFileSync } from 'node:fs';

const { digest, publicKey, signature } = JSON.parse(readFileSync(0, 'utf8'));
const key = createPublicKey({
    key: Buffer.from(`302a300506032b6570032100${publicKey}`, 'hex'),
    format: 'der',
    type: 'spki',
});
const message = Buffer.concat([
    Buffer.from('ALCOMD-EXT-SIGNATURE-V1\0', 'ascii'),
    Buffer.from(digest, 'hex'),
]);
process.exitCode = verify(null, message, key, Buffer.from(signature, 'hex')) ? 0 : 1;
