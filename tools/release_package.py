"""Read public release metadata only after verifying the signed ZIP content."""

from dataclasses import dataclass
import hashlib
import io
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
import tomllib
import unicodedata
import zipfile


MAX_ARCHIVE_BYTES = 64 * 1024**2
MAX_FILE_BYTES = 32 * 1024**2
MAX_TOTAL_BYTES = 128 * 1024**2
MANIFEST = 'alcomd-extension.toml'
SIGNATURE = 'META-INF/alcomd-signature-v1.json'
COMPONENT = 'component/extension.wasm'
REQUIRED = {MANIFEST, SIGNATURE, COMPONENT}
CONTENT_DOMAIN = b'ALCOMD-EXT-CONTENT-SHA256-V1\0'
ID = re.compile(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+')
FINGERPRINT = re.compile(r'ed25519-sha256:[0-9a-f]{64}')
VERSION = re.compile(
    r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
    r'(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
    r'(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
)
FILE_LIMITS = {MANIFEST: 65536, SIGNATURE: 8192}


@dataclass(frozen=True)
class Package:
    extension_id: str
    display_name: str
    publisher: str
    version: str
    api: int
    fingerprint: str
    archive_sha256: str


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f'duplicate JSON member {key!r}')
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f'invalid JSON constant {value!r}')

    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)


def validate_id(value):
    if not isinstance(value, str) or len(value) > 255 or not ID.fullmatch(value):
        raise ValueError('invalid extension ID')
    return value


def validate_fingerprint(value):
    if not isinstance(value, str) or not FINGERPRINT.fullmatch(value):
        raise ValueError('invalid publisher fingerprint')
    return value


def semver_order(version):
    match = VERSION.fullmatch(version) if isinstance(version, str) and len(version) <= 128 else None
    if not match:
        raise ValueError('version must be strict SemVer')
    core = tuple(map(int, match.groups()[:3]))
    if any(part > 2**64 - 1 for part in core):
        raise ValueError('SemVer numeric core is too large')
    prerelease = match[4]
    parts = prerelease.split('.') if prerelease else []
    if any(part.isdigit() and len(part) > 1 and part.startswith('0') for part in parts):
        raise ValueError('numeric pre-release identifiers cannot start with zero')
    order = tuple((0, int(part)) if part.isdigit() else (1, part) for part in parts)
    return (*core, not prerelease, order, match[5] or '')


def path_name(raw):
    parts = raw.removesuffix('/').split('/')
    devices = {'CON', 'PRN', 'AUX', 'NUL', *(f'{stem}{n}' for stem in ('COM', 'LPT') for n in range(1, 10))}
    if len(parts) > 16 or any(
        part in {'', '.', '..'} or part.endswith(('.', ' ')) or '\\' in part or ':' in part
        or any(ord(char) < 32 or ord(char) == 127 for char in part)
        or part.split('.', 1)[0].upper() in devices
        for part in parts
    ):
        raise ValueError('invalid archive path')
    name = unicodedata.normalize('NFC', '/'.join(parts))
    if len(name.encode()) > 512:
        raise ValueError('archive path exceeds the length limit')
    return name


def read_zip(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        eocd_offset = len(raw) - len(archive.comment) - 22
        if eocd_offset < 0 or raw[eocd_offset:eocd_offset + 4] != b'PK\x05\x06':
            raise ValueError('ZIP end record must end at the archive boundary')
        if raw[eocd_offset - 20:eocd_offset - 16] == b'PK\x06\x07':
            raise ValueError('ZIP64 archives are unsupported')
        if not 1 <= len(entries) <= 1024:
            raise ValueError('archive must contain 1 to 1024 entries')
        by_name = {}
        aliases = set()
        directories = set()
        total = 0
        for entry in entries:
            name = path_name(entry.orig_filename)
            alias = name.casefold()
            if alias in aliases:
                raise ValueError(f'colliding archive entries at {name!r}')
            aliases.add(alias)
            directory = entry.is_dir()
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if mode not in {0, stat.S_IFDIR if directory else stat.S_IFREG} or entry.external_attr & 0x440:
                raise ValueError('archive contains a non-regular entry')
            if entry.flag_bits & 1 or entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
                raise ValueError('archive entry has unsupported encryption or compression')
            if directory:
                if entry.file_size or not (name in {'META-INF', 'component'} or name.startswith('component/')):
                    raise ValueError('invalid archive directory')
                directories.add(alias)
                continue
            if name not in REQUIRED and not name.startswith('component/'):
                raise ValueError('unexpected archive root')
            total += entry.file_size
            if entry.file_size > FILE_LIMITS.get(name, MAX_FILE_BYTES) or total > MAX_TOTAL_BYTES:
                raise ValueError('archive decompressed size exceeds the package limits')
            if entry.file_size > max(1, entry.compress_size) * 100:
                raise ValueError('archive entry exceeds the expansion limit')
            by_name[name] = entry
        if not REQUIRED.issubset(by_name):
            raise ValueError('archive is missing required extension files')
        regular_names = aliases - directories
        for name in aliases:
            parent = name.rpartition('/')[0]
            while parent:
                if parent in regular_names:
                    raise ValueError('archive file conflicts with a directory')
                parent = parent.rpartition('/')[0]
        digest = hashlib.sha256(CONTENT_DOMAIN)
        for name in sorted(by_name, key=lambda name: name.encode()):
            if name == SIGNATURE:
                continue
            path_bytes = name.encode()
            entry = by_name[name]
            digest.update(struct.pack('<I', len(path_bytes)))
            digest.update(path_bytes)
            digest.update(struct.pack('<Q', entry.file_size))
            with archive.open(entry) as source:
                for block in iter(lambda: source.read(64 * 1024), b''):
                    digest.update(block)
        manifest = tomllib.loads(archive.read(by_name[MANIFEST]).decode())
        envelope = strict_json(archive.read(by_name[SIGNATURE]).decode())
    return manifest, envelope, digest.hexdigest()


def verify(raw):
    if not 0 < len(raw) <= MAX_ARCHIVE_BYTES:
        raise ValueError('archive is empty or exceeds 64 MiB')
    manifest, envelope, digest = read_zip(raw)
    if not isinstance(envelope, dict) or set(envelope) != {
        'formatVersion', 'algorithm', 'packageDigest', 'publicKey', 'publisherFingerprint', 'signature',
    }:
        raise ValueError('invalid signature envelope fields')
    public = envelope['publicKey']
    signature = envelope['signature']
    if (
        type(envelope['formatVersion']) is not int or envelope['formatVersion'] != 1
        or envelope['algorithm'] != 'ed25519' or envelope['packageDigest'] != digest
        or not isinstance(public, str) or not re.fullmatch(r'[0-9a-f]{64}', public)
        or not isinstance(signature, str) or not re.fullmatch(r'[0-9a-f]{128}', signature)
    ):
        raise ValueError('invalid signature envelope or content digest')
    fingerprint = 'ed25519-sha256:' + hashlib.sha256(bytes.fromhex(public)).hexdigest()
    if any(value != fingerprint for value in (
        envelope['publisherFingerprint'], manifest.get('publisher_key_fingerprint'),
    )):
        raise ValueError('signed package publisher fingerprints do not match')
    result = subprocess.run(
        ['node', str(Path(__file__).with_name('verify_signature.mjs'))],
        input=json.dumps({'digest': digest, 'publicKey': public, 'signature': signature}),
        text=True, capture_output=True, timeout=20, check=False,
    )
    if result.returncode:
        raise ValueError('Ed25519 signature did not verify')
    extension_id = validate_id(manifest.get('id'))
    version = manifest.get('version')
    semver_order(version)
    api = manifest.get('api')
    name = manifest.get('name')
    publisher = manifest.get('publisher_name')
    if type(manifest.get('schema')) is not int or manifest['schema'] != 1 or type(api) is not int or not 1 <= api <= 2**32 - 1:
        raise ValueError('invalid extension manifest schema or API major')
    if not isinstance(name, str) or not name.strip() or len(name) > 120:
        raise ValueError('invalid signed extension display name')
    if not isinstance(publisher, str) or not publisher.strip() or len(publisher) > 120:
        raise ValueError('invalid signed publisher display name')
    return Package(extension_id, name, publisher, version, api, fingerprint, hashlib.sha256(raw).hexdigest())
