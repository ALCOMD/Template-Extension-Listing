"""Discover public extension archives from GitHub.com Releases."""

from contextlib import contextmanager
import hashlib
from tempfile import TemporaryFile
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from release_package import MAX_ARCHIVE_BYTES, strict_json


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, msg, headers, newurl):
        return None


class GitHubAssetRedirect(HTTPRedirectHandler):
    def redirect_request(self, request, response, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if (
            target.scheme != 'https' or not target.hostname
            or not target.hostname.endswith('.githubusercontent.com')
            or target.port is not None or target.username is not None or target.password is not None
        ):
            raise ValueError('GitHub release asset redirected outside its download hosts')
        return super().redirect_request(request, response, code, msg, headers, newurl)


def fetch(opener, url, limit, headers=None):
    with opener.open(Request(url, headers=headers or {}), timeout=45) as response:
        body = response.read(limit + 1)
    if len(body) > limit:
        raise ValueError('GitHub response exceeds its maximum size')
    return body


@contextmanager
def fetch_archive(opener, url):
    with TemporaryFile() as archive:
        size = 0
        digest = hashlib.sha256()
        with opener.open(Request(url), timeout=45) as response:
            while chunk := response.read(min(1024**2, MAX_ARCHIVE_BYTES - size + 1)):
                size += len(chunk)
                if size > MAX_ARCHIVE_BYTES:
                    raise ValueError('GitHub response exceeds its maximum size')
                digest.update(chunk)
                archive.write(chunk)
        archive.seek(0)
        yield archive, size, digest.hexdigest()


def explicit_assets(urls):
    direct = build_opener(NoRedirect())
    github = build_opener(GitHubAssetRedirect())
    for url in urls:
        target = urlsplit(url)
        path = target.path.split('/')
        if target.netloc == 'github.com' and len(path) == 7 and path[3:5] == ['releases', 'download']:
            tag = unquote(path[5], errors='strict')
            opener = github
        else:
            tag = None
            opener = direct
        with fetch_archive(opener, url) as (archive, _, _):
            yield tag, url, archive


def github_assets(repository, max_versions, token=None):
    api = build_opener(NoRedirect())
    download = build_opener(GitHubAssetRedirect())
    headers = {'Accept': 'application/vnd.github+json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    count = 0
    for page in range(1, 33):
        api_url = f'https://api.github.com/repos/{repository}/releases?per_page=100&page={page}'
        releases = strict_json(fetch(api, api_url, 16 * 1024**2, headers))
        if not isinstance(releases, list):
            raise ValueError('GitHub returned an invalid Releases response')
        for release in releases:
            # Drafts may be visible to the workflow token. Only published assets enter the index.
            if release['draft'] or not release['published_at']:
                continue
            candidates = [asset for asset in release['assets'] if asset['name'].endswith('.alcomdextension')]
            if not candidates:
                continue
            tag = release['tag_name']
            if len(candidates) != 1:
                raise ValueError(f'release {tag!r} must expose exactly one .alcomdextension asset')
            asset = candidates[0]
            count += 1
            if count > max_versions or asset['state'] != 'uploaded' or not 0 < asset['size'] <= MAX_ARCHIVE_BYTES:
                raise ValueError(f'release {tag!r} exceeds the limits or has an incomplete asset')
            url = asset['browser_download_url']
            target = urlsplit(url)
            prefix = f'/{repository}/releases/download/'
            path = unquote(target.path, errors='strict')
            if (
                target.scheme != 'https' or target.netloc != 'github.com' or '?' in url or '#' in url
                or path[:len(prefix)].lower() != prefix.lower()
                or path[len(prefix):] != f'{tag}/{asset["name"]}'
            ):
                raise ValueError(f'release {tag!r} has an unexpected download URL')
            # The Release URL must work anonymously, just as it will when read by ALCOMD.
            reported = asset.get('digest')
            with fetch_archive(download, url) as (archive, size, digest):
                if size != asset['size'] or (reported and reported != 'sha256:' + digest):
                    raise ValueError(f'release {tag!r} bytes differ from the GitHub asset metadata')
                yield tag, url, archive
        if len(releases) < 100:
            return
    raise ValueError('too many GitHub Release pages to build this extension listing')
