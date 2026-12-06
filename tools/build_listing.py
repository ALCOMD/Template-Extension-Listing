"""Generate an extension directory and a release source for each entry."""

import argparse
from dataclasses import dataclass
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

from github_releases import explicit_assets, github_assets
from release_package import metadata_text, path_name, read_localizations, semver_order, strict_json, validate_id, verify
from site_images import IMAGE_FIELDS, image_markup, publish_site_images, read_site_images


ROOT = Path(__file__).resolve().parent.parent
MAX_EXTENSIONS = 32
MAX_VERSIONS = 256
MAX_INDEX_BYTES = 1024**2
REPOSITORY = re.compile(r'[A-Za-z0-9-]+/[A-Za-z0-9_.-]+')


@dataclass(frozen=True)
class Listing:
    name: str
    description: str
    publisher: str
    publisher_url: str | None
    publisher_email: str | None
    site_url: str
    info_link: dict[str, str] | None
    images: dict[str, str | Path]
    localizations: dict[str, dict[str, str]]
    theme: dict[str, object] | None


@dataclass(frozen=True)
class Entry:
    id: str
    release_repository: str | None
    releases: tuple[str, ...]

    @property
    def source_path(self):
        return f'{self.id}/index.json'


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


def load_config(path):
    data = strict_json(read_bounded(path, 256 * 1024).decode('utf-8'))
    fields(data, 'source.json',
           {'name', 'description', 'author', 'siteUrl', 'extensions'},
           {'infoLink', 'theme', 'localizations', *IMAGE_FIELDS})
    author = data['author']
    fields(author, 'author', {'name'}, {'url', 'email'})
    if 'url' in author:
        web_url(author['url'], {'http', 'https'}, allow_fragment=True)
    publisher_email = metadata_text(author['email'], 'author.email').strip() if 'email' in author else None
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
    images = read_site_images(data, path.parent)
    settings = Listing(
        text(data['name'], 'name', 120),
        text(data['description'], 'description', 2048, optional=True),
        text(author['name'], 'author.name', 120),
        author.get('url'), publisher_email, data['siteUrl'], info_link, images,
        read_localizations(data.get('localizations', {}), 'source.json.localizations', 'name'), theme,
    )
    extensions = data['extensions']
    if not isinstance(extensions, list) or not 1 <= len(extensions) <= MAX_EXTENSIONS:
        raise ValueError(f'configure between 1 and {MAX_EXTENSIONS} extensions')
    entries = []
    ids = set()
    for entry in extensions:
        fields(entry, 'extension', {'id'}, {'releaseRepository', 'releases'})
        extension_id = validate_id(entry['id'])
        try:
            path_name(extension_id)
        except ValueError as error:
            raise ValueError(f'Extension ID {extension_id!r} cannot be used as a directory name') from error
        if extension_id in ids:
            raise ValueError(f'duplicate configured extension ID {extension_id}')
        ids.add(extension_id)
        if 'releaseRepository' in entry:
            validate_repository(entry['releaseRepository'])
        releases = entry.get('releases', [])
        if 'releases' in entry:
            if ('releaseRepository' in entry or not isinstance(releases, list) or not 1 <= len(releases) <= MAX_VERSIONS):
                raise ValueError(f'{extension_id}: set releases to 1–{MAX_VERSIONS} URLs or use releaseRepository')
            for url in releases:
                https_url(url)
            if len(set(releases)) != len(releases):
                raise ValueError(f'{extension_id} has duplicate release URLs')
        entries.append(Entry(extension_id, entry.get('releaseRepository'), tuple(releases)))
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
        with archive.open('rb') as source:
            original = os.fstat(source.fileno())
            yield tag, url, source
            current = os.fstat(source.fileno())
            if (current.st_size, current.st_mtime_ns) != (original.st_size, original.st_mtime_ns):
                raise ValueError(f'{archive.name} changed during verification')


def display_metadata(package):
    data = {'displayName': package.display_name}
    if package.description is not None:
        data['description'] = package.description
    if package.localizations:
        data['localizations'] = package.localizations
    return data


def build_source(entry, assets):
    versions = {}
    urls = set()
    for tag, url, source in assets:
        try:
            https_url(url)
            package = verify(source)
            if package.extension_id != entry.id or (tag is not None and package.version != tag.removeprefix('v')):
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
    featured, download_url = next(
        (candidate for candidate in ordered if semver_order(candidate[0].version)[3]), ordered[0],
    )
    item = {
        'versions': {
            package.version: {
                'apiMajor': package.api, 'url': url, 'zipSHA256': package.archive_sha256,
                **display_metadata(package),
            }
            for package, url in ordered
        },
    }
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
            **display_metadata(featured),
            'version': featured.version,
            'author': featured.author,
            **({'license': featured.license} if featured.license is not None else {}),
            'sourceUrl': source_url,
            'installUrl': 'alcomd://extensions/add?' + urlencode({'url': source_url}, quote_via=quote),
            'downloadUrl': download_url,
        }
        if featured.licenses_url is not None:
            record['licensesUrl'] = featured.licenses_url
        if featured.keywords:
            record['keywords'] = featured.keywords
        records.append(record)
    directory = {
        'name': listing.name,
        'description': listing.description,
        'publisher': listing.publisher,
        'publisherUrl': listing.publisher_url,
        'infoLink': listing.info_link,
        'extensions': records,
    }
    if listing.publisher_email is not None:
        directory['publisherEmail'] = listing.publisher_email
    if listing.localizations:
        directory['localizations'] = listing.localizations
    if listing.theme is not None:
        directory['theme'] = listing.theme
    return directory, sources


def render_page(data, html, images=None):
    publisher = escape(data['publisher'])
    publisher_email = data.get('publisherEmail')
    publisher_tooltip = f' title="{escape(publisher_email)}"' if publisher_email else ''
    if data['publisherUrl']:
        publisher = f'<a href="{escape(data["publisherUrl"])}"{publisher_tooltip}>{publisher}</a>'
    elif publisher_tooltip:
        publisher = f'<span{publisher_tooltip}>{publisher}</span>'
    info_link = data['infoLink'] or {}
    information_url = info_link.get('url', '')
    information_host = urlsplit(information_url).hostname or ''
    information_icon = (
        'github' if information_host == 'github.com' or information_host.endswith('.github.com') else 'website'
    )
    install_links = ''.join(
        f'<li><a href="{escape(entry["installUrl"])}">{escape(entry["displayName"])}</a>'
        f' · <a href="{escape(entry["downloadUrl"])}">Download extension</a></li>'
        for entry in data['extensions']
    )
    return Template(html).substitute(
        listing_name=escape(data['name']),
        listing_description=escape(data['description']),
        publisher=publisher,
        information_url=escape(information_url),
        information_text=escape(info_link.get('text', '')),
        information_icon=information_icon,
        **image_markup(images or {}),
        noscript_install_links=install_links,
    )


def write_output(output, listing, data, sources, site=None):
    site = ROOT / 'site' if site is None else site
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists() or output.is_symlink():
        raise ValueError('output directory already exists; choose a new directory')
    site_paths = {path.name for path in site.iterdir() if path.name != 'listing.js'} | {
        '.git', '.github', 'assets', 'releases', 'index.json', 'app.js', 'material.js',
        'desktop-list.css', 'material-theme.css', 'material-licenses.txt',
    }
    occupied = {name.casefold(): name for name in sorted(site_paths)}
    for source_path in sources:
        extension_id = Path(source_path).parent.name
        if extension_id in occupied:
            raise ValueError(f'Extension ID {extension_id!r} conflicts with site path {occupied[extension_id]!r}')
    with tempfile.TemporaryDirectory(prefix='.extension-listing-', dir=output.parent) as stage:
        staged = Path(stage) / 'site'
        shutil.copytree(site, staged, ignore=shutil.ignore_patterns('material.js', 'listing.js'))
        image_urls = publish_site_images(listing.images, staged)
        page = staged / 'index.html'
        page.write_text(render_page(data, page.read_text(encoding='utf-8'), image_urls), encoding='utf-8')
        listing_source = (site / 'listing.js').read_text(encoding='utf-8')
        listing_data = json.dumps(json.dumps(data, separators=(',', ':')))
        (staged / 'app.js').write_text(
            f'const listing = JSON.parse({listing_data});\n\n{listing_source}', encoding='utf-8', newline='\n',
        )
        (staged / 'index.json').write_text(
            json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n',
        )
        for path, index in sources.items():
            raw = (json.dumps(index, ensure_ascii=False, indent=2) + '\n').encode()
            if len(raw) > MAX_INDEX_BYTES:
                raise ValueError(f'{path} exceeds the 1 MiB source limit')
            destination = staged / path
            destination.parent.mkdir()
            destination.write_bytes(raw)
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
            repositories = {
                entry.id: validate_repository(entry.release_repository or args.github_repository)
                for entry in entries if not entry.releases
            }
            if len({repo.lower() for repo in repositories.values()}) != len(repositories):
                raise ValueError('each extension needs its own GitHub releases repository')

            def assets_for(entry):
                if entry.releases:
                    return explicit_assets(entry.releases)
                return github_assets(repositories[entry.id], MAX_VERSIONS, os.environ.get('GITHUB_TOKEN'))
        data, sources = make_directory(listing, entries, assets_for)
        write_output(args.output, listing, data, sources)
    except (ValueError, OSError, KeyError, TypeError, zipfile.BadZipFile, subprocess.TimeoutExpired) as error:
        parser.exit(1, f'Listing build failed: {error}\n')
    print(f'Built {len(sources)} extension source(s) in {args.output}')


if __name__ == '__main__':
    main()
