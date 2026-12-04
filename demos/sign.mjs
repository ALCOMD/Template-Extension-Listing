import { createHash, generateKeyPairSync, sign } from 'node:crypto';
import { readFileSync } from 'node:fs';

const input = JSON.parse(readFileSync(0, 'utf8'));
const component = Buffer.from(input.component, 'hex');

function packageDigest(manifest) {
    const hash = createHash('sha256').update('ALCOMD-EXT-CONTENT-SHA256-V1\0');
    // The two signed entries are already in bytewise path order.
    for (const [name, data] of [
        ['alcomd-extension.toml', Buffer.from(manifest)],
        ['component/extension.wasm', component],
    ]) {
        const path = Buffer.from(name);
        const pathLength = Buffer.alloc(4);
        const contentLength = Buffer.alloc(8);
        pathLength.writeUInt32LE(path.length);
        contentLength.writeBigUInt64LE(BigInt(data.length));
        hash.update(pathLength).update(path).update(contentLength).update(data);
    }
    return hash.digest();
}

function signExample(example) {
    const { publicKey, privateKey } = generateKeyPairSync('ed25519');
    const publicBytes = Buffer.from(publicKey.export({ format: 'jwk' }).x, 'base64url');
    const fingerprint = `ed25519-sha256:${createHash('sha256').update(publicBytes).digest('hex')}`;
    const releases = example.versions.map(version => {
        const manifest = `schema = 1
id = ${JSON.stringify(example.id)}
name = ${JSON.stringify(example.name)}
version = ${JSON.stringify(version)}
api = 1
publisher_name = "VRCLearn"
publisher_key_fingerprint = "${fingerprint}"
license = "AGPL-3.0-only"

[entrypoints]
component = "component/extension.wasm"
`;
        const digest = packageDigest(manifest);
        const message = Buffer.concat([Buffer.from('ALCOMD-EXT-SIGNATURE-V1\0'), digest]);
        return {
            version,
            manifest,
            signature: {
                formatVersion: 1,
                algorithm: 'ed25519',
                packageDigest: digest.toString('hex'),
                publicKey: publicBytes.toString('hex'),
                publisherFingerprint: fingerprint,
                signature: sign(null, message, privateKey).toString('hex'),
            },
        };
    });
    return { fingerprint, releases };
}

process.stdout.write(JSON.stringify(input.examples.map(signExample)));
