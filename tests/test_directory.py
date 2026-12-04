import base64
import hashlib
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit
import unittest
from unittest.mock import patch
import zipfile


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from build_listing import build_source, catalog_assets, load_config, local_assets, make_directory, write_output
from github_releases import github_assets
from release_package import CONTENT_DOMAIN, MANIFEST, SIGNATURE


SETTINGS = '''
[listing]
name = "Example & directory"
description = "Browse <extensions>"
publisher = "Example Publisher"
publisher_url = "https://example.invalid/"
site_url = "https://example.invalid/listing/"
repository_url = "https://github.com/example/listing"

[[extensions]]
id = "test.example.one"
category = "Testing"
description = "The first extension"

[[extensions]]
id = "test.example.two"
category = "Tooling"
'''

MAKE_KEY = '''
import {generateKeyPairSync} from 'node:crypto';
const { publicKey, privateKey } = generateKeyPairSync('ed25519');
console.log(JSON.stringify({
    public: publicKey.export({ format: 'jwk' }).x,
    private: privateKey.export({ format: 'pem', type: 'pkcs8' }),
}));
'''

SIGN_DIGEST = '''
import { readFileSync } from 'node:fs';
import { sign } from 'node:crypto';
const { key, digest } = JSON.parse(readFileSync(0, 'utf8'));
const message = Buffer.concat([Buffer.from('ALCOMD-EXT-SIGNATURE-V1\\0'), Buffer.from(digest, 'hex')]);
console.log(sign(null, message, key).toString('hex'));
'''


def node(source, payload=None):
    return subprocess.run(
        ['node', '--input-type=module', '-e', source],
        input=json.dumps(payload), text=True, capture_output=True, check=True, timeout=20,
    ).stdout.strip()


def archive(key, extension_id, version, api=1):
    public = base64.urlsafe_b64decode(key['public'] + '=')
    fingerprint = 'ed25519-sha256:' + hashlib.sha256(public).hexdigest()
    manifest = (
        f'schema = 1\nid = "{extension_id}"\nname = "Signed {extension_id}"\nversion = "{version}"\n'
        f'api = {api}\npublisher_name = "Example"\npublisher_key_fingerprint = "{fingerprint}"\n'
    ).encode()
    files = {MANIFEST: manifest, 'component/extension.wasm': b'\x00asm\x0d\x00\x01\x00'}
    digest = hashlib.sha256(CONTENT_DOMAIN)
    for path, raw in sorted(files.items()):
        name = path.encode()
        digest.update(struct.pack('<I', len(name)) + name + struct.pack('<Q', len(raw)) + raw)
    digest = digest.hexdigest()
    files[SIGNATURE] = json.dumps({
        'formatVersion': 1, 'algorithm': 'ed25519', 'packageDigest': digest, 'publicKey': public.hex(),
        'publisherFingerprint': fingerprint, 'signature': node(SIGN_DIGEST, {'key': key['private'], 'digest': digest}),
    }).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as package:
        for path, raw in files.items():
            package.writestr(path, raw)
    return output.getvalue()


class DirectoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.key = json.loads(node(MAKE_KEY))
        cls.other_key = json.loads(node(MAKE_KEY))

    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = self.root / 'listing.toml'
        self.config.write_text(SETTINGS, encoding='utf-8')

    def test_directory_keeps_each_signed_source_independent(self):
        listing, entries = load_config(self.config)
        records = [
            (entries[0].id, '1.0.0', 1, self.key),
            (entries[0].id, '2.0.0-beta.2', 1, self.key),
            (entries[0].id, '3.0.0', 2, self.key),
            (entries[1].id, '1.0.0', 1, self.other_key),
        ]
        catalog = []
        for extension_id, version, api, key in records:
            name = f'{extension_id}-{version}.alcomdextension'
            (self.root / name).write_bytes(archive(key, extension_id, version, api))
            catalog.append({
                'extension_id': extension_id, 'path': name, 'tag': 'v' + version,
                'url': f'https://example.invalid/packages/{name}',
            })
        catalog_file = self.root / 'assets.json'
        catalog_file.write_text(json.dumps(catalog), encoding='utf-8')
        by_id = catalog_assets(catalog_file, entries)
        page_data, sources = make_directory(listing, entries, lambda entry: local_assets(by_id[entry.id]))
        self.assertEqual([row['id'] for row in page_data['extensions']], [entry.id for entry in entries])
        self.assertEqual(len(sources), 2)
        first, second = page_data['extensions']
        self.assertEqual(first['downloadUrl'], catalog[0]['url'])
        self.assertNotEqual(first['publisherFingerprint'], second['publisherFingerprint'])
        for entry, row in zip(entries, page_data['extensions'], strict=True):
            index = sources[entry.source_path]
            self.assertEqual(index['format'], 'alcomd-extension-source-v1')
            self.assertEqual(set(index['packages']), {entry.id})
            self.assertEqual(row['sourceUrl'], listing.site_url + entry.source_path)
            self.assertEqual(parse_qs(urlsplit(row['installUrl']).query), {'url': [row['sourceUrl']]})
        self.assertEqual(list(sources[entries[0].source_path]['packages'][entries[0].id]['versions']), ['3.0.0', '2.0.0-beta.2', '1.0.0'])
        site = self.root / 'site'
        site.mkdir()
        (site / 'index.html').write_text(
            '<title>$listing_name</title>$asset_banner $listing_description $publisher $featured_source_url',
            encoding='utf-8',
        )
        view = self.root / 'output'
        write_output(view, listing, page_data, sources, site)
        self.assertIn('Example &amp; directory', (view / 'index.html').read_text(encoding='utf-8'))
        self.assertIn('Browse &lt;extensions&gt;', (view / 'index.html').read_text(encoding='utf-8'))
        script = (view / 'listing-data.js').read_text(encoding='utf-8')
        self.assertEqual(json.loads(script.removeprefix('export default ').removesuffix(';\n')), page_data)
        for path, index in sources.items():
            self.assertEqual(json.loads((view / path).read_text(encoding='utf-8')), index)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            write_output(view, listing, page_data, sources, site)

    def test_local_banner_is_copied_as_an_image(self):
        self.config.write_text(SETTINGS.replace('[listing]', '[listing]\nbanner = "banner.png"'), encoding='utf-8')
        image = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9xsAAAAASUVORK5CYII=')
        (self.root / 'banner.png').write_bytes(image)
        listing, entries = load_config(self.config)
        by_id = {
            entry.id: [('v1.0.0', 'https://example.invalid/' + entry.id, archive(self.key, entry.id, '1.0.0'))]
            for entry in entries
        }
        page_data, indexes = make_directory(listing, entries, lambda entry: by_id[entry.id])
        site = self.root / 'site'
        site.mkdir()
        (site / 'index.html').write_text('$asset_banner', encoding='utf-8')
        output = self.root / 'output'
        write_output(output, listing, page_data, indexes, site)
        self.assertEqual((output / 'assets/banner.png').read_bytes(), image)
        self.assertIn('src="assets/banner.png"', (output / 'index.html').read_text(encoding='utf-8'))

    def test_crossed_id_and_key_fail(self):
        _, entries = load_config(self.config)
        one, two = entries
        with self.assertRaisesRegex(ValueError, 'signed extension ID or version'):
            build_source(one, [('v1.0.0', 'https://example.invalid/two', archive(self.key, two.id, '1.0.0'))])
        versions = [
            ('v1.0.0', 'https://example.invalid/one', archive(self.key, one.id, '1.0.0')),
            ('v2.0.0', 'https://example.invalid/two', archive(self.other_key, one.id, '2.0.0')),
        ]
        with self.assertRaisesRegex(ValueError, 'different publisher fingerprint'):
            build_source(one, versions)

    def test_distinct_packages_cannot_share_one_download_url(self):
        listing, entries = load_config(self.config)

        def package_with_shared_url(entry):
            return [('v1.0.0', 'https://example.invalid/shared', archive(self.key, entry.id, '1.0.0'))]

        with self.assertRaisesRegex(ValueError, 'shares a release download URL'):
            make_directory(listing, entries, package_with_shared_url)

    def test_configuration_rejects_unsafe_inputs(self):
        self.config.write_text(SETTINGS.replace('[listing]', '[listing]\nbanner = "../outside.png"'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'configuration directory'):
            load_config(self.config)
        self.config.write_text(SETTINGS.replace('test.example.two', 'test.example.one'), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'duplicate configured extension ID'):
            load_config(self.config)

    def test_github_asset_download_is_anonymous(self):
        _, entries = load_config(self.config)
        raw = archive(self.key, entries[0].id, '1.0.0')
        url = 'https://github.com/example/extension/releases/download/v1.0.0/example.alcomdextension'
        attachment = {
            'name': 'example.alcomdextension', 'state': 'uploaded', 'browser_download_url': url,
            'size': len(raw), 'digest': 'sha256:' + hashlib.sha256(raw).hexdigest(),
        }
        releases = [
            {'draft': True, 'published_at': None, 'tag_name': 'v2.0.0', 'assets': [attachment]},
            {'draft': False, 'published_at': '2026-12-01', 'tag_name': 'v1.0.0', 'assets': [attachment]},
        ]
        with patch('github_releases.fetch', side_effect=[json.dumps(releases).encode(), raw]) as fetch:
            self.assertEqual(list(github_assets('example/extension', 256, 'fixture')), [('v1.0.0', url, raw)])
        self.assertIn('Authorization', fetch.call_args_list[0].args[3])
        self.assertEqual(len(fetch.call_args_list[1].args), 3)


if __name__ == '__main__':
    unittest.main()
