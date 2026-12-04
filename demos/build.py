"""Generate signed sample releases and input files for the public demo listing."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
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
        'description': 'A sample project extension with two signed releases for trying version selection.',
        'versions': ['0.1.0', '0.2.0'],
    },
    {
        'id': 'com.vrclearn.alcomd-listing-demo.workspace-tools',
        'name': 'Example Workspace Tools',
        'category': 'Workspace',
        'description': 'A sample workspace extension for trying installation from a different source.',
        'versions': ['0.1.0'],
    },
]


def sign_examples():
    component = (DEMO / 'demo-component.wasm').read_bytes()
    if hashlib.sha256(component).hexdigest() != COMPONENT_SHA256:
        raise ValueError('the demo component does not match the published no-op fixture')
    result = subprocess.run(
        ['node', str(DEMO / 'sign.mjs')],
        input=json.dumps({'examples': EXAMPLES, 'component': component.hex()}),
        capture_output=True, text=True, timeout=30, check=True,
    )
    return component, json.loads(result.stdout)


def write_archive(path, release, component):
    files = {
        'alcomd-extension.toml': release['manifest'].encode(),
        'component/extension.wasm': component,
        'META-INF/alcomd-signature-v1.json': json.dumps(release['signature']).encode(),
    }
    with ZipFile(path, 'x', allowZip64=False) as archive:
        for name, data in sorted(files.items()):
            entry = ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data, compress_type=ZIP_DEFLATED)


def write_fixture(output, component, signed_examples):
    listing = [
        '[listing]',
        'name = "ALCOMD Extension Listing Demo"',
        'description = "Explore two sample extensions. Both have signed releases and perform no actions in ALCOMD."',
        'publisher = "ALCOMD"',
        'publisher_url = "https://github.com/ALCOMD"',
        f'site_url = "{SITE_URL}"',
        f'repository_url = "{REPOSITORY_URL}"',
        'banner = "banner.png"',
    ]
    assets = output / 'public' / 'assets'
    assets.mkdir(parents=True)
    catalog = []
    for example, signed in zip(EXAMPLES, signed_examples, strict=True):
        listing.extend((
            '', '[[extensions]]',
            f'id = {json.dumps(example["id"])}',
            f'category = {json.dumps(example["category"])}',
            f'description = {json.dumps(example["description"])}',
            f'publisher_fingerprint = {json.dumps(signed["fingerprint"])}',
        ))
        for release in signed['releases']:
            archive = assets / f'{example["id"]}-{release["version"]}.alcomdextension'
            write_archive(archive, release, component)
            catalog.append({
                'extension_id': example['id'],
                'path': archive.relative_to(output).as_posix(),
                'tag': f'v{release["version"]}',
                'url': f'{SITE_URL}assets/{archive.name}',
            })
    (output / 'listing.toml').write_text('\n'.join(listing) + '\n', encoding='utf-8')
    (output / 'assets.json').write_text(json.dumps(catalog, indent=4) + '\n', encoding='utf-8')
    shutil.copyfile(DEMO / 'banner.png', output / 'banner.png')
    shutil.copyfile(DEMO / 'SOURCE.md', output / 'public' / 'DEMO-SOURCE.md')


def generate(output):
    if output.exists() or output.is_symlink():
        raise ValueError('demo output directory already exists')
    component, signed_examples = sign_examples()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.demo-', dir=output.parent) as staging:
        fixture = Path(staging) / 'fixture'
        write_fixture(fixture, component, signed_examples)
        fixture.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='new directory for demo inputs and public release assets')
    args = parser.parse_args()
    try:
        generate(args.output)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, f'Demo build failed: {error}\n')


if __name__ == '__main__':
    main()
