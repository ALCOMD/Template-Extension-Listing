"""Read public release metadata from a validated ALCOMD extension archive."""

from dataclasses import dataclass
import hashlib
import io
import json
import re
import stat
import unicodedata
import zipfile


MAX_ARCHIVE_BYTES = 64 * 1024**2
MAX_FILE_BYTES = 32 * 1024**2
MAX_TOTAL_BYTES = 128 * 1024**2
MANIFEST = 'package.json'
COMPONENT = 'component/extension.wasm'
REQUIRED = {MANIFEST, COMPONENT}
ID = re.compile(r'[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+')
VERSION = re.compile(
    r'(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)'
    r'(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
    r'(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?'
)
LANGUAGE_TAG = re.compile(
    r'(?:[a-z]{2,3}(?:-[a-z]{3}){0,3}|[a-z]{4,8})'
    r'(?:-[a-z]{4})?-(?:[a-z]{2}|[0-9]{3})'
    r'(?P<variants>(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*)'
    r'(?P<extensions>(?:-[0-9a-wy-z](?:-[a-z0-9]{2,8})+)*)'
    r'(?:-x(?:-[a-z0-9]{1,8})+)?',
    re.ASCII | re.IGNORECASE,
)
FILE_LIMITS = {MANIFEST: 65536}
REQUIRED_MANIFEST = {
    'schema', 'id', 'displayName', 'version', 'api', 'publisher_name', 'license',
    'entrypoints', 'interfaces', 'permissions',
}
OPTIONAL_MANIFEST = {
    'description', 'localizations', 'resources', 'installation_terms', 'local_ipc_targets', 'cli', 'mcp', 'ui',
}


@dataclass(frozen=True)
class Package:
    extension_id: str
    display_name: str
    publisher: str
    license: str
    version: str
    api: int
    archive_sha256: str
    description: str | None
    localizations: dict[str, dict[str, str]]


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


def display_name(value, label):
    if (not isinstance(value, str) or not value.strip() or len(value) > 120
            or any(unicodedata.category(char) == 'Cc' for char in value)):
        raise ValueError(f'{label} must contain 1 to 120 characters and no control characters')
    return value


def description_text(value, label):
    if not isinstance(value, str) or not value.strip() or len(value.encode()) > 2048 or '\0' in value:
        raise ValueError(f'{label} must be nonblank, contain at most 2048 UTF-8 bytes, and contain no NUL')
    return value


def valid_language_tag(tag):
    match = LANGUAGE_TAG.fullmatch(tag)
    if not match:
        return False
    variants = match['variants'].lower().split('-')[1:]
    extensions = re.findall(r'-(\w)(?=-)', match['extensions'].lower(), re.ASCII)
    return len(variants) == len(set(variants)) and len(extensions) == len(set(extensions))


def read_localizations(data, path, name_field):
    if not isinstance(data, dict):
        raise ValueError(f'{path} must be a JSON object')
    seen = set()
    for locale, fields in data.items():
        label = f'{path}.{locale}'
        if not valid_language_tag(locale):
            raise ValueError(f'{label} must have a valid language tag containing a region')
        if locale.lower() in seen:
            raise ValueError(f'{label} is a duplicate locale')
        seen.add(locale.lower())
        if not isinstance(fields, dict) or not fields or fields.keys() - {name_field, 'description'}:
            raise ValueError(f'{label} must provide {name_field} or description')
        if name_field in fields:
            display_name(fields[name_field], f'{label}.{name_field}')
        if 'description' in fields:
            description_text(fields['description'], f'{label}.description')
    return data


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
                if entry.file_size or not (name == 'component' or name.startswith('component/')):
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
        broken_entry = archive.testzip()
        if broken_entry is not None:
            raise ValueError(f'archive entry failed its CRC check: {broken_entry!r}')
        manifest = strict_json(archive.read(by_name[MANIFEST]).decode('utf-8'))
        if not isinstance(manifest, dict):
            raise ValueError('extension manifest must be a JSON object')
        return manifest


def verify(raw):
    if not 0 < len(raw) <= MAX_ARCHIVE_BYTES:
        raise ValueError('archive is empty or exceeds 64 MiB')
    manifest = read_zip(raw)
    missing = REQUIRED_MANIFEST - manifest.keys()
    if missing:
        raise ValueError(f'extension manifest is missing required fields: {", ".join(sorted(missing))}')
    if manifest.keys() - (REQUIRED_MANIFEST | OPTIONAL_MANIFEST):
        raise ValueError('invalid extension manifest fields')
    if manifest['entrypoints'] != {'component': COMPONENT}:
        raise ValueError('invalid extension component entrypoint')
    for section in ('interfaces', 'permissions'):
        declarations = manifest[section]
        if (not isinstance(declarations, dict) or declarations.keys() != {'required', 'optional'}
                or any(not isinstance(items, list) or any(not isinstance(item, str) for item in items)
                       for items in declarations.values())):
            raise ValueError(f'invalid extension manifest {section} declarations')
    extension_id = validate_id(manifest.get('id'))
    version = manifest.get('version')
    semver_order(version)
    api = manifest.get('api')
    name = display_name(manifest['displayName'], 'package.json.displayName')
    description = description_text(manifest['description'], 'package.json.description') if 'description' in manifest else None
    localizations = read_localizations(manifest.get('localizations', {}), 'package.json.localizations', 'displayName')
    publisher = manifest.get('publisher_name')
    license_name = manifest['license']
    if type(manifest.get('schema')) is not int or manifest['schema'] != 1 or type(api) is not int or not 1 <= api <= 2**32 - 1:
        raise ValueError('invalid extension manifest schema or API major')
    if not isinstance(publisher, str) or not publisher.strip() or len(publisher) > 120:
        raise ValueError('invalid publisher display name')
    if not isinstance(license_name, str) or not license_name.strip():
        raise ValueError('invalid extension license')
    return Package(extension_id, name, publisher, license_name, version, api, hashlib.sha256(raw).hexdigest(), description, localizations)
