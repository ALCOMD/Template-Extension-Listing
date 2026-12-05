import base64
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import parse_qs, urlsplit
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from build_listing import build_source, catalog_assets, load_config, local_assets, make_directory, render_page, write_output
from github_releases import explicit_assets, github_assets
from release_package import COMPONENT, MANIFEST


SETTINGS = {
    'name': 'Example & directory',
    'description': 'Browse <extensions>',
    'author': {'name': 'Example Publisher', 'url': 'https://example.invalid/'},
    'siteUrl': 'https://example.invalid/listing/',
    'extensions': [
        {'id': 'test.example.one'},
        {'id': 'test.example.two'},
    ],
}


def archive(extension_id, version, api=1, publisher='Example', extra_path=None, omit_requirements=None,
            manifest_path=MANIFEST, manifest_bytes=None, display=None):
    manifest = {
        'schema': 1,
        'id': extension_id,
        'displayName': extension_id,
        'version': version,
        'api': api,
        'publisher_name': publisher,
        'license': 'AGPL-3.0-only',
        'entrypoints': {'component': COMPONENT},
        **(display or {}),
    }
    for section in ('interfaces', 'permissions'):
        if section != omit_requirements:
            manifest[section] = {'required': [], 'optional': []}
    if manifest_bytes is None:
        manifest_bytes = json.dumps(manifest).encode('utf-8')
    files = {manifest_path: manifest_bytes, COMPONENT: b'\x00asm\x0d\x00\x01\x00'}
    if extra_path is not None:
        files[extra_path] = b'not an extension component'
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as package:
        for path, raw in files.items():
            package.writestr(path, raw)
    return output.getvalue()


class DirectoryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.config = self.root / 'source.json'
        self.settings = deepcopy(SETTINGS)
        self.write_config()

    def write_config(self):
        self.config.write_text(json.dumps(self.settings), encoding='utf-8')

    def test_directory_keeps_each_extension_source_independent(self):
        listing, entries = load_config(self.config)
        records = [
            (entries[0].id, '1.0.0', 1, 'First publisher'),
            (entries[0].id, '2.0.0-beta.2', 1, 'Updated publisher'),
            (entries[0].id, '3.0.0', 2, 'Updated publisher'),
            (entries[1].id, '1.0.0', 1, 'Second publisher'),
        ]
        catalog = []
        for extension_id, version, api, publisher in records:
            name = f'{extension_id}-{version}.alcomdextension'
            (self.root / name).write_bytes(archive(extension_id, version, api, publisher))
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
        self.assertEqual(first['version'], '1.0.0')
        self.assertEqual(first['downloadUrl'], catalog[0]['url'])
        self.assertEqual(first['publisher'], 'First publisher')
        self.assertEqual(second['publisher'], 'Second publisher')
        for entry, row in zip(entries, page_data['extensions'], strict=True):
            index = sources[entry.source_path]
            self.assertEqual(index['format'], 'alcomd-extension-source-v1')
            self.assertEqual(set(index['packages']), {entry.id})
            package = index['packages'][entry.id]
            self.assertEqual(set(package), {'versions'})
            for version, metadata in package['versions'].items():
                blob = (self.root / f'{entry.id}-{version}.alcomdextension').read_bytes()
                self.assertEqual(metadata['zipSHA256'], hashlib.sha256(blob).hexdigest())
                self.assertEqual(metadata['displayName'], entry.id)
            self.assertEqual(row['sourceUrl'], listing.site_url + entry.source_path)
            self.assertEqual(parse_qs(urlsplit(row['installUrl']).query), {'url': [row['sourceUrl']]})
        self.assertEqual(list(sources[entries[0].source_path]['packages'][entries[0].id]['versions']), ['3.0.0', '2.0.0-beta.2', '1.0.0'])
        site = self.root / 'site'
        site.mkdir()
        (site / 'index.html').write_text(
            '<title>$listing_name</title>$asset_banner $listing_description $publisher <noscript><ul>$noscript_install_links</ul></noscript>',
            encoding='utf-8',
        )
        view = self.root / 'output'
        write_output(view, listing, page_data, sources, site)
        rendered = (view / 'index.html').read_text(encoding='utf-8')
        self.assertIn('Example &amp; directory', rendered)
        self.assertIn('Browse &lt;extensions&gt;', rendered)
        for row in (first, second):
            self.assertIn(f'<li><a href="{row["installUrl"]}">', rendered)
        script = (view / 'listing-data.js').read_text(encoding='utf-8')
        self.assertEqual(json.loads(script.removeprefix('export default ').removesuffix(';\n')), page_data)
        for path, index in sources.items():
            self.assertEqual(json.loads((view / path).read_text(encoding='utf-8')), index)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            write_output(view, listing, page_data, sources, site)

    def test_localizations_follow_the_selected_archive_version(self):
        self.settings['localizations'] = {
            'zh-CN': {'name': '示例目录'},
            'ja-JP': {'description': '拡張機能を探す'},
        }
        display = {
            'description': 'The first extension',
            'localizations': {
                'zh-CN': {'displayName': 'Example Name', 'description': '示例扩展'},
                'en-GB': {'displayName': 'Example Name preview'},
            },
        }
        self.write_config()
        listing, entries = load_config(self.config)
        assets = {
            entry.id: [('v1.0.0', 'https://example.invalid/' + entry.id, archive(
                entry.id, '1.0.0', display=display if entry == entries[0] else None,
            ))]
            for entry in entries
        }
        assets[entries[0].id].append(('v2.0.0-beta', 'https://example.invalid/pre', archive(
            entries[0].id, '2.0.0-beta', display={'description': 'Prerelease description'},
        )))
        localized, sources = make_directory(listing, entries, lambda entry: assets[entry.id])
        self.assertEqual(localized['localizations'], self.settings['localizations'])
        first, second = localized['extensions']
        self.assertEqual({key: first[key] for key in display}, display)
        self.assertNotIn('localizations', second)
        versions = sources[entries[0].source_path]['packages'][entries[0].id]['versions']
        self.assertEqual({key: versions['1.0.0'][key] for key in display}, display)
        self.assertEqual(versions['2.0.0-beta']['description'], 'Prerelease description')
        self.assertNotIn('localizations', versions['2.0.0-beta'])

    def test_localization_validation(self):
        invalid = (
            ({'fr': {'displayName': 'Example'}}, 'containing a region'),
            ({'zh-CN': {'name': 'Example'}}, 'must provide displayName or description'),
            ({'zh-CN': {'displayName': ' '}}, '120 characters'),
            ({'zh-CN': {'description': 50}}, '2048 UTF-8 bytes'),
            ({'ja-JP': {'description': '拡' * 683}}, '2048 UTF-8 bytes'),
            ({'en-US': {'description': 'one'}, 'en-us': {'displayName': 'two'}}, 'duplicate locale'),
        )
        _, entries = load_config(self.config)
        for localizations, error in invalid:
            with self.subTest(error=error):
                with self.assertRaisesRegex(ValueError, error):
                    build_source(entries[0], [('v1.0.0', 'https://example.invalid/archive', archive(
                        entries[0].id, '1.0.0', display={'localizations': localizations},
                    ))])

    def test_local_banner_is_copied_as_an_image(self):
        self.settings['bannerUrl'] = 'banner.png'
        self.write_config()
        image = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a9xsAAAAASUVORK5CYII=')
        (self.root / 'banner.png').write_bytes(image)
        listing, entries = load_config(self.config)
        by_id = {
            entry.id: [('v1.0.0', 'https://example.invalid/' + entry.id, archive(entry.id, '1.0.0'))]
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

    def test_wrong_id_or_version_and_duplicate_version_are_rejected(self):
        _, entries = load_config(self.config)
        one, two = entries
        for archive_id, version in [(two.id, '1.0.0'), (one.id, '2.0.0')]:
            with self.subTest(archive_id=archive_id, version=version):
                with self.assertRaisesRegex(ValueError, 'extension ID or version'):
                    build_source(one, [('v1.0.0', 'https://example.invalid/archive', archive(archive_id, version))])
        versions = [
            ('v1.0.0', 'https://example.invalid/one', archive(one.id, '1.0.0')),
            ('v1.0.0', 'https://example.invalid/two', archive(one.id, '1.0.0', publisher='Updated publisher')),
        ]
        with self.assertRaisesRegex(ValueError, 'duplicate release version'):
            build_source(one, versions)

    def test_extension_release_rejects_entries_outside_the_package_roots(self):
        _, entries = load_config(self.config)
        entry = entries[0]
        raw = archive(entry.id, '1.0.0', extra_path='metadata/extra.json')
        with self.assertRaisesRegex(ValueError, 'unexpected archive root'):
            build_source(entry, [('v1.0.0', 'https://example.invalid/archive', raw)])

    def test_extension_release_requires_interfaces_and_permissions(self):
        _, entries = load_config(self.config)
        entry = entries[0]
        for section in ('interfaces', 'permissions'):
            with self.subTest(section=section):
                raw = archive(entry.id, '1.0.0', omit_requirements=section)
                with self.assertRaisesRegex(ValueError, f'missing required fields: {section}'):
                    build_source(entry, [('v1.0.0', 'https://example.invalid/archive', raw)])

    def test_release_manifest_requires_strict_json_at_the_package_root(self):
        _, entries = load_config(self.config)
        entry = entries[0]
        cases = [
            (MANIFEST, b'{"schema":1,"schema":1}', 'duplicate JSON member'),
            (MANIFEST, b'{"interfaces":{"required":[],"required":[]}}', 'duplicate JSON member'),
            (MANIFEST, b'[]', 'must be a JSON object'),
            (MANIFEST, b'\xef\xbb\xbf{}', 'Unexpected UTF-8 BOM'),
            (MANIFEST, b'\xff', 'invalid start byte'),
            (MANIFEST, b'{"api":NaN}', 'invalid JSON constant'),
            ('alcomd-extension.toml', b'schema = 1', 'unexpected archive root'),
        ]
        for path, manifest, error in cases:
            with self.subTest(path=path, manifest=manifest, error=error):
                raw = archive(entry.id, '1.0.0', manifest_path=path, manifest_bytes=manifest)
                with self.assertRaisesRegex(ValueError, error):
                    build_source(entry, [('v1.0.0', 'https://example.invalid/archive', raw)])

    def test_demo_release_assets_and_catalog_match(self):
        demo = self.root / 'demo'
        subprocess.run([sys.executable, '-B', ROOT / 'demos/build.py', demo], check=True)
        release = demo / 'release'
        checksums = {}
        for line in (release / 'SHA256SUMS.txt').read_text(encoding='ascii').splitlines():
            digest, filename = line.split('  ', 1)
            self.assertNotIn(filename, checksums)
            checksums[filename] = digest
        self.assertEqual(len(checksums), 4)
        self.assertEqual({path.name for path in release.iterdir()}, {*checksums, 'SHA256SUMS.txt'})
        for filename, digest in checksums.items():
            self.assertEqual(hashlib.sha256((release / filename).read_bytes()).hexdigest(), digest)

        listing, entries = load_config(demo / 'source.json')
        catalog_file = demo / 'assets.json'
        catalog = catalog_assets(catalog_file, entries)
        _, sources = make_directory(listing, entries, lambda entry: local_assets(catalog[entry.id]))
        self.assertEqual(len(entries), 2)
        for entry in entries:
            package = sources[entry.source_path]['packages'][entry.id]
            versions = package['versions']
            self.assertEqual(set(versions), {'1.1.0'})
            filename = f'{entry.id}-1.1.0.alcomdextension'
            self.assertEqual(versions['1.1.0']['url'],
                             f'https://github.com/ALCOMD/Template-Extension-Listing/releases/download/v1.1.0/{filename}')
            self.assertEqual(versions['1.1.0']['zipSHA256'], checksums[filename])
            with zipfile.ZipFile(release / filename) as demo_archive:
                manifest = demo_archive.read('package.json')
            self.assertEqual(manifest, (release / f'{entry.id}-1.1.0.package.json').read_bytes())
            original = json.loads(manifest)
            self.assertTrue(all(display['displayName'] == original['displayName']
                                for display in versions['1.1.0']['localizations'].values()))

    def test_distinct_packages_cannot_share_one_download_url(self):
        listing, entries = load_config(self.config)

        def package_with_shared_url(entry):
            return [('v1.0.0', 'https://example.invalid/shared', archive(entry.id, '1.0.0'))]

        with self.assertRaisesRegex(ValueError, 'shares a release download URL'):
            make_directory(listing, entries, package_with_shared_url)

    def test_configuration_rejects_unsafe_inputs(self):
        self.settings['bannerUrl'] = '../outside.png'
        self.write_config()
        with self.assertRaisesRegex(ValueError, 'configuration directory'):
            load_config(self.config)
        del self.settings['bannerUrl']
        self.settings['extensions'][1]['id'] = self.settings['extensions'][0]['id']
        self.write_config()
        with self.assertRaisesRegex(ValueError, 'duplicate configured extension ID'):
            load_config(self.config)

    def test_optional_info_link_uses_the_configured_label_and_domain_icon(self):
        for url, icon in [
            ('https://github.com/example/listing', 'github'),
            ('https://gist.github.com/example/listing', 'github'),
            ('http://github.com.example.invalid/manual#intro', 'website'),
        ]:
            with self.subTest(url=url):
                self.settings['infoLink'] = {'url': url, 'text': 'Read the <manual>'}
                self.write_config()
                listing, _ = load_config(self.config)
                html = render_page({
                    'publisher': listing.publisher, 'publisherUrl': listing.publisher_url,
                    'name': listing.name, 'description': listing.description,
                    'infoLink': listing.info_link, 'banner': None, 'extensions': [],
                }, '$information_url | $information_text | $information_icon')
                self.assertEqual(html, f'{url} | Read the &lt;manual&gt; | {icon}')
        for info, error in [
            ({'url': 'https://example.invalid/'}, 'infoLink has missing or unknown fields'),
            ({'url': 'javascript:alert(1)', 'text': 'Unsafe'}, 'valid anonymous web URL'),
        ]:
            with self.subTest(info=info):
                self.settings['infoLink'] = info
                self.write_config()
                with self.assertRaisesRegex(ValueError, error):
                    load_config(self.config)

    def test_theme_is_carried_to_the_web_build_only(self):
        def package(entry):
            return [('v1.0.0', f'https://example.invalid/{entry.id}.alcomdextension', archive(entry.id, '1.0.0'))]

        listing, entries = load_config(self.config)
        default_page, default_sources = make_directory(listing, entries, package)
        self.assertNotIn('theme', default_page)

        theme = {'color': '#5F8A62', 'variant': 'tonal-spot'}
        self.settings['theme'] = theme
        self.write_config()
        listing, entries = load_config(self.config)
        page, sources = make_directory(listing, entries, package)
        self.assertEqual(page['theme'], theme)
        self.assertEqual(sources, default_sources)

    def test_configuration_requires_strict_json(self):
        cases = (
            ('{"author": {"name": "One", "name": "Two"}}', 'duplicate JSON member'),
            ('{"description": NaN}', 'invalid JSON constant'),
            ('[]', 'source.json has missing or unknown fields'),
        )
        for config, error in cases:
            with self.subTest(error=error):
                self.config.write_text(config, encoding='utf-8')
                with self.assertRaisesRegex(ValueError, error):
                    load_config(self.config)

    def test_github_asset_download_is_anonymous(self):
        _, entries = load_config(self.config)
        raw = archive(entries[0].id, '1.0.0')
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

    def test_explicit_releases_fetch_only_the_configured_archives(self):
        url = 'https://github.com/example/extension/releases/download/v1.1.0/example.alcomdextension'
        self.settings['extensions'][0]['releases'] = [url]
        self.write_config()
        _, entries = load_config(self.config)
        blob = archive(entries[0].id, '1.1.0')
        with patch('github_releases.fetch', return_value=blob) as fetch:
            records = list(explicit_assets(entries[0].releases))
        self.assertEqual(records, [('v1.1.0', url, blob)])
        self.assertEqual(fetch.call_count, 1)
        _, featured, _ = build_source(entries[0], records)
        self.assertEqual(featured.version, '1.1.0')


if __name__ == '__main__':
    unittest.main()
