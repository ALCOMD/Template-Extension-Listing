"""Build the release assets for the template's starter extension."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from demos.build import load_component, write_archive
from tools.publish_release import CHECKSUMS, sha256, version_for
from tools.release_package import FILE_LIMITS, MANIFEST, MAX_FILE_BYTES, semver_order, strict_json, validate_id, verify


ROOT = Path(__file__).resolve().parent.parent


def bounded_bytes(path, limit):
    with path.open('rb') as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise ValueError(f'{path.name} exceeds its size limit')
    return raw


def build_release(tag, output, manifest_path, component_path):
    version = version_for(tag)
    semver_order(version)
    manifest = bounded_bytes(manifest_path, FILE_LIMITS[MANIFEST])
    metadata = strict_json(manifest.decode('utf-8'))
    if not isinstance(metadata, dict) or metadata.get('version') != version:
        raise ValueError('the package.json version must match the release tag')
    extension_id = validate_id(metadata.get('id'))
    component = bounded_bytes(component_path, MAX_FILE_BYTES) if component_path else load_component()
    if not component.startswith(b'\x00asm\x0d\x00\x01\x00'):
        raise ValueError('expected a WebAssembly component')
    if output.exists() or output.is_symlink():
        raise ValueError('release asset directory already exists')

    output.parent.mkdir(parents=True, exist_ok=True)
    stem = f'{extension_id}-{version}'
    with TemporaryDirectory(prefix='.extension-release-', dir=output.parent) as staging:
        release = Path(staging) / 'release'
        release.mkdir()
        archive = release / f'{stem}.alcomdextension'
        write_archive(archive, manifest, component)
        verify(archive.read_bytes())
        manifest_asset = release / f'{stem}.package.json'
        manifest_asset.write_bytes(manifest)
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
