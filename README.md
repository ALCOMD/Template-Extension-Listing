# ALCOMD Extension Listing Template

[Open the live example](https://alcomd.github.io/Template-Extension-Listing/)

Publish a Material 3 directory for one or more ALCOMD extensions. Each row represents one extension and links to its own installable HTTPS source. ALCOMD reads all available versions from that source and lets the user choose a version during installation.

## Set up a listing

1. Use **Use this template** to create a repository, then edit `listing.toml`. Set the listing name, publisher, public HTTPS URL and GitHub repository. You can add an optional 5:1 banner as a PNG, JPEG, or WebP file in the repository.
2. Add a `[[extensions]]` entry for each signed extension ID. Set its category and description. The first entry supplies the source URL and install button above the searchable directory. Each row uses its own source URL.
3. Publish signed `.alcomdextension` archives as GitHub Releases. Make each release tag match the signed SemVer, optionally with a `v` prefix. Use one release repository per extension and configure `release_repository` on each entry hosted elsewhere. Pin each `publisher_fingerprint` to its public signing identity.
4. Run **Build extension listing** in Actions. It also runs after release changes in this repository. For releases in other repositories or releases published with a workflow token, run it manually.
5. To publish to GitHub Pages, select **GitHub Actions** as the publishing source, set the repository variable `ALCOMD_PUBLISH_PAGES` to `true`, and run the workflow. You can use another HTTPS host by uploading the generated site artifact.

The build verifies Ed25519 signatures against canonical package content, checks package IDs, SemVer and publisher keys, and writes one ALCOMD v1 source document per extension. The published site contains the Material Web bundle and its license notices. It loads its UI and data from the same host.

## Local build

Use Python 3.11+ and Node.js 24. From the template root, run these commands with your listing configuration and a fresh output directory.

```sh
npm ci --ignore-scripts
python -B tools/build_listing.py --github-repository owner/extension --output dist/site
node tools/build-material.mjs dist/site
python -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

To build from local archives, replace `--github-repository owner/extension` with `--catalog assets.json`. Each catalog entry contains `extension_id`, `tag`, `path`, and the public HTTPS `url` where those exact archive bytes will be served. The installation links use `site_url` even in a local preview.

The page layout follows the published [VRChat listing example](https://vrchat-community.github.io/template-package-listing/). Buttons, text fields, icon buttons, menus, dialogs, and typography use [Material Web 2.5.0](https://github.com/material-components/material-web), the version used by ALCOMD Desktop. Material Web is in maintenance mode and is bundled from the locked dependencies.

## Rebuild the example

The example uses two no-op extensions signed with disposable publisher keys. The example tools generate the inputs and the public archive files in a fresh directory.

```sh
python -B demos/build.py dist/demo-inputs
python -B tools/build_listing.py --config dist/demo-inputs/listing.toml --catalog dist/demo-inputs/assets.json --output dist/demo-site
node tools/build-material.mjs dist/demo-site
```

Copy `dist/demo-inputs/public/` into `dist/demo-site/`, keeping the generated banner in `assets/`. Publish the archives and their indexes together since regenerating the example creates fresh demo signatures.
