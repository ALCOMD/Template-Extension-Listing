# ALCOMD Extension Listing Template

[Open the live example](https://alcomd.github.io/Template-Extension-Listing/)

Publish a Material 3 directory for one or more ALCOMD extensions. Each row represents one extension and links to its own installable HTTPS source. ALCOMD reads all available versions from that source and lets the user choose a version during installation.

## Set up a listing

1. Use **Use this template** to create a repository, then edit `listing.toml`. Set the listing name, publisher, public HTTPS URL and GitHub repository. You can add an optional 5:1 banner as a PNG, JPEG, or WebP file in the repository.
2. Add a `[[extensions]]` entry for each extension ID. You can also set its description. Each row installs from its own source URL. The details dialog shows and copies that URL for manual installation.
3. Publish `.alcomdextension` archives with a root `package.json` as GitHub Releases. Make each release tag match the manifest version, optionally with a `v` prefix. For automatic discovery, use one release repository per extension and configure `release_repository` on each entry hosted elsewhere.
4. Run **Build extension listing** in Actions. It also runs after release changes in this repository. For releases in other repositories or releases published with a workflow token, run it manually.
5. To publish to GitHub Pages, select **GitHub Actions** as the publishing source, set the repository variable `ALCOMD_PUBLISH_PAGES` to `true`, and run the workflow. You can use another HTTPS host by uploading the generated site artifact.

The build validates extension archives, checks extension IDs and release versions, and writes one ALCOMD v1 source document per extension with each release archive's SHA-256. The published site contains the Material Web bundle and its license notices. It loads its UI and data from the same host.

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

The directory uses ALCOMD Desktop’s `DesktopList` with its matching table styles and scroll area. React renders the directory, and OverlayScrollbars provides the same scroll behavior as the desktop list. Both dependencies are pinned to the desktop versions and bundled locally. The rest of the page continues to use static markup and Material Web.

The **Color mode** and **Language** buttons above the listing offer the desktop app’s System, Light, and Dark modes and its English, Simplified Chinese, and Japanese interface languages. System mode follows the browser’s preferences. Selections are saved for this listing in the browser. The adjacent **GitHub** button opens the configured repository.

### Localize the listing content

Publishers can translate the directory title and description, and the display name and description of each extension. Use `en-US`, `zh-CN`, or `ja-JP` as the locale key. The page uses the base value for each field without a translation. These translations apply only to the web directory. The extension source documents served to ALCOMD always use the base values.

```toml
[listing.translations.zh-CN]
name = "示例扩展目录"
description = "查看并安装示例扩展。"

[[extensions]]
id = "example.tools.notes"
description = "Add notes to a project."

[extensions.translations.zh-CN]
display_name = "项目笔记"
description = "为项目添加笔记。"
```

## Rebuild the example

The example uses two no-op extensions. The example tools generate the directory inputs and the five assets for the template's GitHub Release in a fresh directory.

```sh
python -B demos/build.py dist/demo-inputs
python -B tools/build_listing.py --config dist/demo-inputs/listing.toml --catalog dist/demo-inputs/assets.json --output dist/demo-site
node tools/build-material.mjs dist/demo-site
```

Upload the contents of `dist/demo-inputs/release/` to the example's `v1.0.0` Release. It contains two extension archives, their separately downloadable `package.json` manifests, and a single `SHA256SUMS.txt`. Copy `dist/demo-inputs/public/` into `dist/demo-site/`. The template's own Pages site deploys the example built with `--catalog` from its `demo` branch, and the two source indexes point to the archives in the Release.
