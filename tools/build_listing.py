"""Generate an extension directory and a release source for each entry."""

import argparse
from dataclasses import dataclass
import hashlib
from html import escape
import json
import os
from pathlib import Path
import re
import shutil
from string import Template
import subprocess
import tempfile
from urllib.parse import quote, urlencode, urlsplit
import zipfile

from github_releases import github_assets
from release_package import (
    MAX_ARCHIVE_BYTES, path_name, semver_order, strict_json, validate_id, verify,
)


ROOT = Path(__file__).resolve().parent.parent
MAX_EXTENSIONS = 32
MAX_VERSIONS = 256
MAX_INDEX_BYTES = 1024**2
MAX_BANNER_BYTES = 8 * 1024**2
SUPPORTED_LOCALES = {'en-US', 'zh-CN', 'ja-JP'}
REPOSITORY = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')


@dataclass(frozen=True)
class Listing:
    name: str
    description: str
    publisher: str
    publisher_url: str | None
    site_url: str
    info_link: dict[str, str] | None
    banner: Path | None
    translations: dict[str, dict[str, str]]
    theme: dict[str, object] | None


@dataclass(frozen=True)
class Entry:
    id: str
    display_name: str | None
    description: str
    release_repository: str | None
    translations: dict[str, dict[str, str]]

    @property
    def source_path(self):
        # Use readable URLs unless the name would be impractical on Windows.
        path = f'sources/{self.id}.json'
        if len(self.id) <= 128:
            try:
                path_name(path)
                return path
            except ValueError:
                pass
        return f'sources/{hashlib.sha256(self.id.encode()).hexdigest()}.json'


def read_bounded(path, limit):
    with path.open('rb') as source:
        data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f'{path.name} exceeds its size limit')
    return data


def web_url(value, schemes, *, allow_fragment=False):
    if (
        not isinstance(value, str) or len(value.encode()) > 8192 or '\\' in value
        or any(char.isspace() or ord(char) < 32 or ord(char) == 127 for char in value)
    ):
        raise ValueError('expected a valid anonymous web URL')
    parts = urlsplit(value)
    if (
        parts.scheme not in schemes or not parts.hostname or parts.username is not None
        or (parts.port is not None and parts.port <= 0) or (not allow_fragment and '#' in value)
    ):
        raise ValueError('expected a valid anonymous web URL')
    return parts


def https_url(value):
    return web_url(value, {'https'})


def validate_repository(value):
    if not isinstance(value, str) or not REPOSITORY.fullmatch(value) or value.split('/')[1] in {'.', '..'}:
        raise ValueError('release repository must be a GitHub owner/name')
    return value


def fields(record, name, required, optional):
    if not isinstance(record, dict) or not required <= record.keys() or record.keys() - required - optional:
        raise ValueError(f'{name} has missing or unknown fields')


def text(value, name, limit, optional=False):
    if not isinstance(value, str) or len(value) > limit or (not optional and not value.strip()):
        raise ValueError(f'{name} must contain {"at most" if optional else "1 to"} {limit} characters')
    return value


def extension_description(value, name):
    description = text(value, name, 2048, optional=True)
    if len(description.encode()) > 2048:
        raise ValueError(f'{name} must contain at most 2048 UTF-8 bytes')
    return description


def read_translations(value, section, name_field):
    section += '.translations'
    fields(value, section, set(), SUPPORTED_LOCALES)
    translations = {}
    for locale, translation in value.items():
        label = f'{section}.{locale}'
        fields(translation, label, set(), {name_field, 'description'})
        localized = {}
        if name_field in translation:
            localized[name_field] = text(translation[name_field], f'{label}.{name_field}', 120)
        if 'description' in translation:
            description_label = f'{label}.description'
            localized['description'] = (
                extension_description(translation['description'], description_label)
                if name_field == 'displayName'
                else text(translation['description'], description_label, 2048, optional=True)
            )
        if localized:
            translations[locale] = localized
    return translations


def banner_file(directory, banner):
    relative = Path(text(banner, 'bannerUrl', 512))
    resolved_directory = directory.resolve()
    resolved = (resolved_directory / relative).resolve()
    if relative.is_absolute() or not resolved.is_relative_to(resolved_directory):
        raise ValueError('banner must identify a file within the listing configuration directory')
    if resolved.suffix.lower() not in {'.png', '.webp', '.jpg', '.jpeg'}:
        raise ValueError('banner must be a PNG, WebP, or JPEG image')
    return resolved


def read_banner(path):
    raw = read_bounded(path, MAX_BANNER_BYTES)
    suffix = path.suffix.lower()
    if suffix == '.png' and raw.startswith(b'\x89PNG\r\n\x1a\n'):
        return raw
    if suffix == '.webp' and raw.startswith(b'RIFF') and raw[8:12] == b'WEBP':
        return raw
    if suffix in {'.jpg', '.jpeg'} and raw.startswith(b'\xff\xd8\xff'):
        return raw
    raise ValueError('banner bytes do not match the declared image format')


def load_config(path):
    data = strict_json(read_bounded(path, 256 * 1024).decode('utf-8'))
    fields(data, 'source.json',
           {'name', 'description', 'author', 'siteUrl', 'extensions'},
           {'bannerUrl', 'infoLink', 'theme', 'translations'})
    author = data['author']
    fields(author, 'author', {'name'}, {'url'})
    if 'url' in author:
        https_url(author['url'])
    site = https_url(data['siteUrl'])
    if '?' in data['siteUrl'] or not site.path.endswith('/'):
        raise ValueError('siteUrl must be the HTTPS site root ending in / with no query')
    info_link = data.get('infoLink')
    if 'infoLink' in data:
        fields(info_link, 'infoLink', {'url', 'text'}, set())
        web_url(info_link['url'], {'http', 'https'}, allow_fragment=True)
        text(info_link['text'], 'infoLink.text', 120)
    theme = data.get('theme')
    if 'theme' in data:
        fields(theme, 'theme', set(), {'color', 'variant'})
    banner = banner_file(path.parent, data['bannerUrl']) if 'bannerUrl' in data else None
    settings = Listing(
        text(data['name'], 'name', 120),
        text(data['description'], 'description', 2048, optional=True),
        text(author['name'], 'author.name', 120),
        author.get('url'), data['siteUrl'], info_link, banner,
        read_translations(data.get('translations', {}), 'listing', 'name'), theme,
    )
    extensions = data['extensions']
    if not isinstance(extensions, list) or not 1 <= len(extensions) <= MAX_EXTENSIONS:
        raise ValueError(f'configure between 1 and {MAX_EXTENSIONS} extensions')
    entries = []
    ids = set()
    for entry in extensions:
        fields(entry, 'extension', {'id'}, {'displayName', 'description', 'releaseRepository', 'translations'})
        extension_id = validate_id(entry['id'])
        if extension_id in ids:
            raise ValueError(f'duplicate configured extension ID {extension_id}')
        ids.add(extension_id)
        description = extension_description(entry.get('description', ''), 'extension description')
        if 'displayName' in entry:
            text(entry['displayName'], 'extension displayName', 120)
        if 'releaseRepository' in entry:
            validate_repository(entry['releaseRepository'])
        entries.append(Entry(
            extension_id, entry.get('displayName'),
            description, entry.get('releaseRepository'),
            read_translations(entry.get('translations', {}), 'extension', 'displayName'),
        ))
    return settings, entries


def catalog_assets(path, entries):
    records = strict_json(read_bounded(path, MAX_INDEX_BYTES).decode())
    if not isinstance(records, list):
        raise ValueError('asset catalog must be a JSON array')
    by_id = {entry.id: [] for entry in entries}
    for record in records:
        fields(record, 'asset catalog entry', {'extension_id', 'path', 'tag', 'url'}, set())
        if not all(isinstance(value, str) for value in record.values()):
            raise ValueError('asset catalog fields must be strings')
        extension_id = record['extension_id']
        if extension_id not in by_id:
            raise ValueError(f'asset catalog references unconfigured extension {extension_id!r}')
        archive = path.parent / record['path']
        if archive.suffix != '.alcomdextension':
            raise ValueError('catalog archive path must end in .alcomdextension')
        if len(by_id[extension_id]) == MAX_VERSIONS:
            raise ValueError(f'{extension_id} exceeds the {MAX_VERSIONS}-version limit')
        by_id[extension_id].append((record['tag'], record['url'], archive))
    return by_id


def local_assets(records):
    for tag, url, archive in records:
        yield tag, url, read_bounded(archive, MAX_ARCHIVE_BYTES)


def build_source(entry, assets):
    versions = {}
    urls = set()
    for tag, url, raw in assets:
        try:
            https_url(url)
            package = verify(raw)
            if package.extension_id != entry.id or package.version != tag.removeprefix('v'):
                raise ValueError('extension ID or version does not match the configured entry and tag')
            if package.version in versions or url in urls:
                raise ValueError('duplicate release version or download URL')
        except (ValueError, zipfile.BadZipFile) as error:
            raise ValueError(f'{entry.id} release {tag!r}: {error}') from error
        versions[package.version] = package, url
        urls.add(url)
    if not versions:
        raise ValueError(f'no published extension archives found for {entry.id}')
    ordered = [versions[key] for key in sorted(versions, key=semver_order, reverse=True)]
    supported = [candidate for candidate in ordered if candidate[0].api == 1]
    stable = next((candidate for candidate in supported if semver_order(candidate[0].version)[3]), None)
    featured, download_url = stable or (supported or ordered)[0]
    item = {
        'displayName': entry.display_name or featured.display_name,
        'versions': {
            package.version: {'apiMajor': package.api, 'url': url, 'zipSHA256': package.archive_sha256}
            for package, url in ordered
        },
    }
    if entry.description:
        item['description'] = entry.description
    return {'format': 'alcomd-extension-source-v1', 'packages': {entry.id: item}}, featured, download_url


def make_directory(listing, entries, assets_for):
    records = []
    sources = {}
    urls = set()
    for entry in entries:
        index, featured, download_url = build_source(entry, assets_for(entry))
        version_urls = {version['url'] for version in index['packages'][entry.id]['versions'].values()}
        if urls & version_urls:
            raise ValueError(f'{entry.id} shares a release download URL with another extension')
        urls.update(version_urls)
        sources[entry.source_path] = index
        source_url = listing.site_url + entry.source_path
        record = {
            'id': entry.id,
            'displayName': index['packages'][entry.id]['displayName'],
            'description': entry.description,
            'version': featured.version,
            'publisher': featured.publisher,
            'sourceUrl': source_url,
            'installUrl': 'alcomd://extensions/add?' + urlencode({'url': source_url}, quote_via=quote),
            'downloadUrl': download_url,
        }
        if entry.translations:
            record['translations'] = entry.translations
        records.append(record)
    directory = {
        'name': listing.name,
        'description': listing.description,
        'publisher': listing.publisher,
        'publisherUrl': listing.publisher_url,
        'infoLink': listing.info_link,
        'banner': f'assets/banner{listing.banner.suffix.lower()}' if listing.banner else None,
        'extensions': records,
    }
    if listing.translations:
        directory['translations'] = listing.translations
    if listing.theme is not None:
        directory['theme'] = listing.theme
    return directory, sources


def render_page(data, html):
    publisher = escape(data['publisher'])
    if data['publisherUrl']:
        publisher = f'<a href="{escape(data["publisherUrl"])}">{publisher}</a>'
    info_link = data['infoLink'] or {}
    information_url = info_link.get('url', '')
    information_host = urlsplit(information_url).hostname or ''
    information_icon = (
        'github' if information_host == 'github.com' or information_host.endswith('.github.com') else 'website'
    )
    banner = ''
    if data['banner']:
        banner = f'<img class="listing-banner" src="{escape(data["banner"])}" width="900" height="180" alt="">'
    install_links = ''.join(
        f'<li><a href="{escape(entry["installUrl"])}">{escape(entry["displayName"])}</a></li>'
        for entry in data['extensions']
    )
    return Template(html).substitute(
        listing_name=escape(data['name']),
        listing_description=escape(data['description']),
        publisher=publisher,
        information_url=escape(information_url),
        information_text=escape(info_link.get('text', '')),
        information_icon=information_icon,
        asset_banner=banner,
        noscript_install_links=install_links,
    )


def write_output(output, listing, data, sources, site=None):
    site = ROOT / 'site' if site is None else site
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise ValueError('output directory already exists; choose a new directory')
    with tempfile.TemporaryDirectory(prefix='.extension-listing-', dir=output.parent) as stage:
        staged = Path(stage) / 'site'
        shutil.copytree(site, staged, ignore=shutil.ignore_patterns('material.js'))
        page = staged / 'index.html'
        page.write_text(render_page(data, page.read_text(encoding='utf-8')), encoding='utf-8')
        # Serialize as a standalone module so all strings, including HTML, stay data.
        (staged / 'listing-data.js').write_text('export default ' + json.dumps(data, indent=4) + ';\n', encoding='utf-8')
        (staged / 'sources').mkdir()
        for path, index in sources.items():
            raw = (json.dumps(index, ensure_ascii=False, indent=2) + '\n').encode()
            if len(raw) > MAX_INDEX_BYTES:
                raise ValueError(f'{path} exceeds the 1 MiB source limit')
            (staged / path).write_bytes(raw)
        if listing.banner:
            target = staged / data['banner']
            target.parent.mkdir(exist_ok=True)
            target.write_bytes(read_banner(listing.banner))
        staged.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=ROOT / 'source.json')
    parser.add_argument('--output', type=Path, required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--catalog', type=Path, help='local archives and their public URLs')
    source.add_argument('--github-repository', help='default GitHub Releases owner/name')
    args = parser.parse_args()
    try:
        listing, entries = load_config(args.config)
        if args.catalog:
            by_id = catalog_assets(args.catalog, entries)

            def assets_for(entry):
                return local_assets(by_id[entry.id])
        else:
            repositories = {entry.id: validate_repository(entry.release_repository or args.github_repository) for entry in entries}
            if len({repo.lower() for repo in repositories.values()}) != len(entries):
                raise ValueError('each extension needs its own GitHub releases repository')

            def assets_for(entry):
                return github_assets(repositories[entry.id], MAX_VERSIONS, os.environ.get('GITHUB_TOKEN'))
        data, sources = make_directory(listing, entries, assets_for)
        write_output(args.output, listing, data, sources)
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile, subprocess.TimeoutExpired) as error:
        parser.exit(1, f'Listing build failed: {error}\n')
    print(f'Built {len(sources)} extension source(s) in {args.output}')


if __name__ == '__main__':
    main()
