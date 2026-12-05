# Changelog

This file records notable changes to the ALCOMD Extension Listing template.
It follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Build, check, and preview the starter extension or your own release assets through GitHub Actions. A matching stable version tag publishes the verified assets and refreshes the installation directory.
- Customize Material 3 light and dark colors with an optional `theme.color` and `theme.variant`.

### Changed

- Configure the extension listing with `source.json`.
- Use the optional `infoLink` for the toolbar link and select its icon from the link host.
- Read `displayName`, `description`, and `localizations` from each release archive and include them in that version's extension source record.
- Match the VPM listing's regional locale fallback, narrow-screen operation menu, and details layout.

### Fixed

- Resolve namespaced stylesheet paths when collecting third-party license notices on Linux.
- Start Pages builds from the default branch after a release so the deployment honors default-branch protection.

## [1.0.0] - 2026-12-05

### Added

- A Material 3 extension directory with an ALCOMD Desktop list, System, Light, and Dark color modes, and English, Simplified Chinese, and Japanese localization.
- A listing generator that reads the root `package.json` of each extension archive and creates an installable HTTPS source index per extension with the ZIP SHA-256. The template includes a workflow for building and publishing the directory to GitHub Pages.
- A live directory with Project and Workspace examples at version 1.0.0. Each example can be opened directly in ALCOMD or added using its source URL.
- GitHub Release downloads for both example archives and their standalone `package.json` manifests. `SHA256SUMS.txt` covers all four downloads.

[Unreleased]: https://github.com/ALCOMD/Template-Extension-Listing/compare/v1.0.0...main
[1.0.0]: https://github.com/ALCOMD/Template-Extension-Listing/releases/tag/v1.0.0
