"""Generate sample releases and input files for the public demo listing."""

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


DEMO = Path(__file__).resolve().parent
TEMPLATE = DEMO.parent
SITE_URL = 'https://alcomd.github.io/Template-Extension-Listing/'
REPOSITORY_URL = 'https://github.com/ALCOMD/Template-Extension-Listing'
COMPONENT_SHA256 = '1c8139618472c6b838c8107872582e7464893db4cf371524c2283dc299c2b726'
DEMO_VERSION = '1.0.0'
LISTING_LOCALIZATIONS = {
    'zh-CN': {
        'name': 'ALCOMD 扩展目录示例',
        'description': '这是一个 ALCOMD 扩展发布目录示例。',
    },
    'ja-JP': {
        'name': 'ALCOMD 拡張機能カタログのサンプル',
        'description': 'ALCOMD 拡張機能を掲載する配布カタログのサンプルです。',
    },
}
EXAMPLES = [
    {
        'id': 'com.vrclearn.alcomd.template-extension-listing.project',
        'displayName': 'Project Extension Sample',
        'description': 'Open ALCOMD from the catalog to review and install this sample extension.',
        'localizations': {
            'zh-CN': {
                'description': '从目录打开 ALCOMD，查看并安装这个示例扩展。',
            },
            'ja-JP': {
                'description': 'カタログから ALCOMD を開き、このサンプルの内容を確認してインストールできます。',
            },
        },
    },
    {
        'id': 'com.vrclearn.alcomd.template-extension-listing.workspace',
        'displayName': 'Workspace Extension Sample',
        'description': 'Copy the extension source URL and add this sample manually in ALCOMD.',
        'localizations': {
            'zh-CN': {
                'description': '复制扩展源地址，在 ALCOMD 中手动添加这个示例扩展。',
            },
            'ja-JP': {
                'description': '拡張機能ソースの URL をコピーして、このサンプルを ALCOMD に手動で追加できます。',
            },
        },
    },
]


def load_component():
    component = (DEMO / 'demo-component.wasm').read_bytes()
    if hashlib.sha256(component).hexdigest() != COMPONENT_SHA256:
        raise ValueError('the demo component does not match the published no-op fixture')
    return component


def write_archive(path, manifest, component, license_content=None, *, max_archive_bytes=None):
    """Write bytes or copy a (path, expected size) pair into an archive entry."""
    files = {
        'package.json': manifest,
        'component/extension.wasm': component,
    }
    if license_content is not None:
        files['LICENSE.md'] = license_content
    with path.open('xb') as output:
        with ZipFile(output, 'w', allowZip64=False) as archive:
            for name, data in sorted(files.items()):
                if isinstance(data, bytes):
                    source, size = BytesIO(data), len(data)
                else:
                    source_path, size = data
                    source = source_path.open('rb')
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                entry.compress_type = ZIP_DEFLATED
                entry.file_size = size
                remaining = size
                with source, archive.open(entry, 'w') as member:
                    while chunk := source.read(min(1024**2, remaining + 1)):
                        remaining -= len(chunk)
                        if remaining < 0:
                            raise ValueError(f'{name} changed size during packaging')
                        member.write(chunk)
                        if max_archive_bytes is not None and output.tell() > max_archive_bytes:
                            raise ValueError('archive exceeds the compressed size limit')
                    if remaining:
                        raise ValueError(f'{name} changed size during packaging')
        if max_archive_bytes is not None and output.tell() > max_archive_bytes:
            raise ValueError('archive exceeds the compressed size limit')


def listing_source():
    config = json.loads((TEMPLATE / 'source.json').read_text(encoding='utf-8'))
    branding = ('bannerUrl', 'bannerDarkUrl', 'faviconUrl', 'faviconDarkUrl')
    return {
        'name': 'ALCOMD Extension Catalog Example',
        'description': 'Example listing of ALCOMD extensions.',
        'author': {'name': 'ALCOMD', 'url': 'https://github.com/ALCOMD'},
        'siteUrl': SITE_URL,
        'infoLink': {'url': REPOSITORY_URL, 'text': 'View on GitHub'},
        **{field: config[field] for field in branding if field in config},
        'localizations': LISTING_LOCALIZATIONS,
        'extensions': [{'id': example['id']} for example in EXAMPLES],
    }


def write_fixture(output, component):
    release = output / 'release'
    release.mkdir(parents=True)
    tag = f'v{DEMO_VERSION}'
    catalog = []
    for example in EXAMPLES:
        asset_stem = f'{example["id"]}-{DEMO_VERSION}'
        manifest = (json.dumps({
            'schema': 1,
            'id': example['id'],
            'displayName': example['displayName'],
            'description': example['description'],
            'localizations': {
                locale: {'displayName': example['displayName'], **fields}
                for locale, fields in example['localizations'].items()
            },
            'version': DEMO_VERSION,
            'api': 1,
            'author': {
                'name': 'VRCLearn',
                'email': 'noreply@vrclearn.com',
                'url': 'https://github.com/VRCLearn',
            },
            'licensesUrl': 'https://github.com/ALCOMD/Template-Extension-Listing/blob/main/LICENSE',
            'keywords': ['example'],
            'license': 'AGPL-3.0-only',
            'entrypoints': {'component': 'component/extension.wasm'},
            'interfaces': {'required': [], 'optional': []},
            'permissions': {'required': [], 'optional': []},
        }, indent=4, ensure_ascii=False) + '\n').encode('utf-8')
        archive = release / f'{asset_stem}.alcomdextension'
        write_archive(archive, manifest, component)
        (release / f'{asset_stem}.package.json').write_bytes(manifest)
        catalog.append({
            'extension_id': example['id'],
            'path': archive.relative_to(output).as_posix(),
            'tag': tag,
            'url': f'{REPOSITORY_URL}/releases/download/{tag}/{archive.name}',
        })
    checksums = ''.join(
        f'{hashlib.sha256(asset.read_bytes()).hexdigest()}  {asset.name}\n'
        for asset in sorted(release.iterdir())
    )
    (release / 'SHA256SUMS.txt').write_bytes(checksums.encode('ascii'))
    (output / 'source.json').write_text(json.dumps(listing_source(), ensure_ascii=False, indent=4) + '\n', encoding='utf-8')
    (output / 'assets.json').write_text(json.dumps(catalog, indent=4) + '\n', encoding='utf-8')
    shutil.copytree(TEMPLATE / 'assets', output / 'assets')
    (output / 'public').mkdir()
    shutil.copyfile(DEMO / 'SOURCE.md', output / 'public' / 'DEMO-SOURCE.md')


def generate(output):
    if output.exists() or output.is_symlink():
        raise ValueError('demo output directory already exists')
    component = load_component()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.demo-', dir=output.parent) as staging:
        fixture = Path(staging) / 'fixture'
        write_fixture(fixture, component)
        fixture.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory for demo inputs and public release assets')
    args = parser.parse_args()
    try:
        generate(args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Demo build failed: {error}\n')


if __name__ == '__main__':
    main()
