"""Generate sample releases and input files for the public demo listing."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


DEMO = Path(__file__).resolve().parent
SITE_URL = 'https://alcomd.github.io/Template-Extension-Listing/'
REPOSITORY_URL = 'https://github.com/ALCOMD/Template-Extension-Listing'
COMPONENT_SHA256 = '1c8139618472c6b838c8107872582e7464893db4cf371524c2283dc299c2b726'
EXAMPLES = [
    {
        'id': 'com.vrclearn.alcomd-listing-demo.project-notes',
        'name': 'Example Project Notes',
        'category': 'Project tools',
        'description': 'A sample project extension with two releases for trying version selection.',
        'versions': ['0.3.0', '0.4.0'],
    },
    {
        'id': 'com.vrclearn.alcomd-listing-demo.workspace-tools',
        'name': 'Example Workspace Tools',
        'category': 'Workspace',
        'description': 'A sample workspace extension for trying installation from a different source.',
        'versions': ['0.2.0'],
    },
]


def load_component():
    component = (DEMO / 'demo-component.wasm').read_bytes()
    if hashlib.sha256(component).hexdigest() != COMPONENT_SHA256:
        raise ValueError('the demo component does not match the published no-op fixture')
    return component


def write_archive(path, example, version, component):
    manifest = f'''schema = 1
id = {json.dumps(example['id'])}
name = {json.dumps(example['name'])}
version = {json.dumps(version)}
api = 1
publisher_name = "VRCLearn"
license = "AGPL-3.0-only"

[entrypoints]
component = "component/extension.wasm"
'''
    files = {
        'alcomd-extension.toml': manifest.encode(),
        'component/extension.wasm': component,
    }
    with ZipFile(path, 'x', allowZip64=False) as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def listing_toml():
    listing = [
        '[listing]',
        'name = "ALCOMD Extension Listing Demo"',
        'description = "Explore two sample extensions. They perform no actions in ALCOMD."',
        'publisher = "ALCOMD"',
        'publisher_url = "https://github.com/ALCOMD"',
        f'site_url = "{SITE_URL}"',
        f'repository_url = "{REPOSITORY_URL}"',
        'banner = "banner.png"',
    ]
    for example in EXAMPLES:
        listing.extend((
            '', '[[extensions]]',
            f'id = {json.dumps(example["id"])}',
            f'category = {json.dumps(example["category"])}',
            f'description = {json.dumps(example["description"])}',
        ))
    return '\n'.join(listing) + '\n'


def write_fixture(output, component):
    assets = output / 'public' / 'assets'
    assets.mkdir(parents=True)
    catalog = []
    for example in EXAMPLES:
        for version in example['versions']:
            archive = assets / f'{example["id"]}-{version}.alcomdextension'
            write_archive(archive, example, version, component)
            catalog.append({
                'extension_id': example['id'],
                'path': archive.relative_to(output).as_posix(),
                'tag': f'v{version}',
                'url': f'{SITE_URL}assets/{archive.name}',
            })
    (output / 'listing.toml').write_text(listing_toml(), encoding='utf-8')
    (output / 'assets.json').write_text(json.dumps(catalog, indent=4) + '\n', encoding='utf-8')
    shutil.copyfile(DEMO / 'banner.png', output / 'banner.png')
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
