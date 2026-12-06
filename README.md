# ALCOMD Extension Listing Template

[Open the live example](https://alcomd.github.io/Template-Extension-Listing/)

Publish a Material 3 directory for one or more ALCOMD extensions. Each row represents one extension and links to its own installable HTTPS source. ALCOMD reads all available versions from that source and lets the user choose a version during installation.

## Set up a listing

1. Use **Use this template** to create a repository, then edit `source.json`. Set the listing name, description, `author.name`, and the public HTTPS site root in `siteUrl`. You can set `author.url` to an HTTP or HTTPS homepage and `author.email` for the publisher tooltip. Set `infoLink.url` and `infoLink.text` for an optional toolbar link. GitHub addresses use the GitHub icon. Other addresses use the Material website icon. The text becomes the tooltip and accessible name.
2. Add an entry in `extensions` for each extension ID. Each row installs from its own source URL, which the details dialog also shows for manual installation. Use `releaseRepository` to discover GitHub Releases from another repository, or list exact archive URLs in `releases` to select particular published versions. Use direct HTTPS URLs for archives outside GitHub Releases.
3. To publish to GitHub Pages, select **GitHub Actions** as the publishing source and set the repository variable `ALCOMD_PUBLISH_PAGES` to `true`. For another HTTPS host, use the generated site artifact.
4. Publish an extension with the workflow below, or run **Build extension listing** from the default branch to refresh an existing listing. The workflow also refreshes after ordinary GitHub Release changes in this repository. If an extension is published in another repository, run the listing workflow manually.

The build validates extension archives, checks extension IDs and release versions, and writes one ALCOMD v1 source document per extension. Each version records its archive's SHA-256 and the display metadata from its own `package.json`. The published site contains the Material Web bundle and its license notices. It loads its UI and data from the same host.

The build combines the directory data and website behavior into `app.js` and publishes the same directory data as the root `index.json`. It displays the highest stable version, or the highest prerelease when an extension has no stable version. Each extension's install source is published at `<extension-id>/index.json`. The build fails with the affected extension ID if it cannot be used as a directory name or conflicts with a site path.

## Customize the colors

Set optional `theme.color` to a six-digit hex color and `theme.variant` to an ALCOMD scheme. The build generates both light and dark Material 3 colors from the same seed. With no customization, the site uses the desktop defaults of `#6CB6FF` and `vibrant`.

```json
{
    "theme": {
        "color": "#5F8A62",
        "variant": "tonal-spot"
    }
}
```

The variants are `vibrant`, `tonal-spot`, `fidelity`, `monochrome`, `neutral`, `expressive`, `content`, `rainbow`, and `fruit-salad`. Put these fields in `source.json` before building the site.

### Banner and favicon

Both images are optional. Declare them in `source.json`.

```json
{
    "bannerUrl": "assets/banner.png",
    "bannerDarkUrl": "assets/banner-dark.png",
    "faviconUrl": "assets/favicon.png",
    "faviconDarkUrl": "assets/favicon-dark.png"
}
```

Without a dark image, the corresponding default image is used in both modes. Each dark image requires its default field. Both images follow the page’s Light, Dark, or System appearance setting. The banner keeps the same 5:1 area in every mode.

Use HTTP(S) URLs or files relative to `source.json`. Local banners support AVIF, GIF, JPEG, PNG, and WebP. Local favicons support ICO and PNG. Each local file can be up to 8 MiB and is copied to the published site.

## Publish an extension

The included starter is a no-op extension with a working WebAssembly lifecycle component. Its manifest is `starter/package.json`. The repository's root `package.json` configures the listing's Node.js build. The manifest requires `author.name` and `author.email` and supports optional `author.url`, `licensesUrl`, and `keywords`. Declare `license` in the manifest or place a `LICENSE.md` file beside it. The starter builder includes that file at the archive root. The extension ZIP follows ALCOMD's VPM emergency ceilings of 1 GiB for the archive, 1 GiB per file, 4 GiB total uncompressed, and a 1,000× expansion ratio per entry.

1. Update the starter manifest and match its extension ID in `source.json`. To publish your own code, adapt the repository-local build step in [the release workflow](.github/workflows/release.yml). Build your WebAssembly component first, then pass its path to `tools.build_release` with `--component`, or run your own packager to generate the same three assets in `dist/release`. If you move the manifest, pass its path with `--manifest` and update the workflow's version check.
2. Run **Publish extension release** manually in Actions and enter the version in the manifest, such as `0.1.0`. The preview uses read-only repository access and uploads only the `release-assets` workflow artifact, which contains the archive, its identical standalone JSON manifest, and `SHA256SUMS.txt`.
3. Push the commit and a matching stable version tag such as `v0.1.0`. The tag-push workflow builds the same assets, verifies them, publishes the GitHub Release, and starts the listing workflow on the default branch. It verifies existing releases on reruns and refuses to overwrite differing assets.

For a local preview of the unchanged starter, use Python 3.11 or later.

```sh
python -B tools/publish_release.py check-version --tag v0.1.0 --manifest starter/package.json
python -B -m tools.build_release --tag v0.1.0 --assets dist/release
python -B tools/publish_release.py verify --tag v0.1.0 --assets dist/release
```

## Local build

Use Python 3.11+ and Node.js 24. From the template root, run these commands with your listing configuration and a fresh output directory.

```sh
npm ci --ignore-scripts
python -B tools/build_listing.py --github-repository owner/extension --output dist/site
node tools/build-material.mjs dist/site
python -m http.server 8000 --bind 127.0.0.1 --directory dist/site
```

To build from local archives, replace `--github-repository owner/extension` with `--catalog assets.json`. Each catalog entry contains `extension_id`, `tag`, `path`, and the public HTTPS `url` where those exact archive bytes will be served. The installation links use `siteUrl` even in a local preview.

The page layout follows the published [VRChat listing example](https://vrchat-community.github.io/template-package-listing/). Buttons, text fields, icon buttons, menus, dialogs, and typography use [Material Web 2.5.0](https://github.com/material-components/material-web), the version used by ALCOMD Desktop. Material Web is in maintenance mode and is bundled from the locked dependencies.

The directory uses ALCOMD Desktop’s `DesktopList` with its matching table styles and scroll area. React renders the directory, and OverlayScrollbars provides the same scroll behavior as the desktop list. Both dependencies are pinned to the desktop versions and bundled locally. The rest of the page continues to use static markup and Material Web.

The **Color mode** and **Language** buttons above the listing offer the desktop app’s System, Light, and Dark modes and its English, Simplified Chinese, and Japanese interface languages. System mode follows the browser’s preferences. Selections are saved for this listing in the browser. When configured, the adjacent icon button opens the URL in `infoLink`.

### Localize listing and extension text

Use `localizations` in `source.json` to choose what each interface locale displays for the listing title and description. Extension authors use the same field in the archive's root `package.json` for each version's `displayName` and optional `description`. Values can include the original wording in any locale.

Each key must be a complete BCP 47 language tag with a region, such as `en-US`, `zh-CN`, `ja-JP`, or `zh-Hant-TW`. Each field first uses the complete matching tag, ignoring case. It then tries tags that differ only in region, ordered by their full ASCII lowercase spelling, and finally uses the original value. Each lookup uses the first entry that supplies the field.

Relevant `source.json` fields for a translated listing:

```json
{
    "name": "Example Extension Listing",
    "description": "Browse and install example extensions.",
    "author": {
        "name": "Example Studio"
    },
    "siteUrl": "https://example.invalid/extensions/",
    "infoLink": {
        "url": "https://github.com/example/extensions",
        "text": "View on GitHub"
    },
    "localizations": {
        "zh-CN": {
            "name": "示例扩展目录",
            "description": "查看并安装示例扩展。"
        }
    },
    "extensions": [
        { "id": "example.tools.notes" }
    ]
}
```

Relevant `package.json` fields for an extension with its original name and a localized description:

```json
{
    "id": "example.tools.notes",
    "displayName": "Project Notes",
    "description": "Add notes to a project.",
    "localizations": {
        "zh-CN": {
            "displayName": "Project Notes",
            "description": "为项目添加笔记。"
        }
    }
}
```

## Rebuild the example

The example uses two no-op extensions. The example tools generate the directory inputs and the five assets for the template's GitHub Release in a fresh directory.

```sh
python -B demos/build.py dist/demo-inputs
python -B tools/build_listing.py --config dist/demo-inputs/source.json --catalog dist/demo-inputs/assets.json --output dist/demo-site
node tools/build-material.mjs dist/demo-site
```

The `v1.0.0` example build produces two extension archives, their separately downloadable `package.json` manifests, and a single `SHA256SUMS.txt`. Copy `dist/demo-inputs/public/` into `dist/demo-site/` to reproduce the full site. The template repository publishes this example from its `demo` branch. Its starter extension is available for workflow previews.
