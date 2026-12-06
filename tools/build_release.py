"""Build the release assets for the template's starter extension."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from demos.build import load_component, write_archive
from tools.publish_release import CHECKSUMS, sha256, version_for
from tools.release_package import (
    LICENSE, MAX_ARCHIVE_BYTES, MAX_ENTRY_BYTES, MAX_TOTAL_BYTES, semver_order, strict_json, validate_id, verify,
)


ROOT = Path(__file__).resolve().parent.parent


def entry_size(path):
    size = path.stat().st_size
    if size > MAX_ENTRY_BYTES:
        raise ValueError(f'{path.name} exceeds the package entry size limit')
    return size


def build_release(tag, output, manifest_path, component_path):
    version = version_for(tag)
    semver_order(version)
    manifest_size = entry_size(manifest_path)
    with manifest_path.open('rb') as stream:
        manifest = stream.read(manifest_size + 1)
    if len(manifest) != manifest_size:
        raise ValueError('package.json changed size during packaging')
    metadata = strict_json(manifest.decode('utf-8'))
    if not isinstance(metadata, dict) or metadata.get('version') != version:
        raise ValueError('the package.json version must match the release tag')
    extension_id = validate_id(metadata.get('id'))
    del metadata
    license_path = manifest_path.with_name(LICENSE)
    license_content = (license_path, entry_size(license_path)) if license_path.is_file() else None
    if component_path:
        component_size = entry_size(component_path)
        component = (component_path, component_size)
        with component_path.open('rb') as stream:
            header = stream.read(8)
    else:
        component = load_component()
        component_size = len(component)
        header = component[:8]
    if manifest_size + component_size + (license_content[1] if license_content else 0) > MAX_TOTAL_BYTES:
        raise ValueError('archive decompressed size exceeds the package limits')
    if header != b'\x00asm\x0d\x00\x01\x00':
        raise ValueError('expected a WebAssembly component')
    if output.exists() or output.is_symlink():
        raise ValueError('release asset directory already exists')

    output.parent.mkdir(parents=True, exist_ok=True)
    stem = f'{extension_id}-{version}'
    with TemporaryDirectory(prefix='.extension-release-', dir=output.parent) as staging:
        release = Path(staging) / 'release'
        release.mkdir()
        archive = release / f'{stem}.alcomdextension'
        write_archive(archive, manifest, component, license_content, max_archive_bytes=MAX_ARCHIVE_BYTES)
        manifest_asset = release / f'{stem}.package.json'
        manifest_asset.write_bytes(manifest)
        del manifest
        with archive.open('rb') as source:
            verify(source)
        checksums = ''.join(
            f'{sha256(asset)}  {asset.name}\n'
            for asset in (archive, manifest_asset)
        )
        (release / CHECKSUMS).write_bytes(checksums.encode('ascii'))
        release.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', required=True)
    parser.add_argument('--assets', type=Path, required=True, help='new output directory')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'starter/package.json')
    parser.add_argument('--component', type=Path, help='build output of your WebAssembly component')
    args = parser.parse_args()
    try:
        build_release(args.tag, args.assets, args.manifest, args.component)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Release build failed: {error}\n')
    print(f'Built release assets in {args.assets}')


if __name__ == '__main__':
    main()
