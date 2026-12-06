# Changelog

This file records notable changes to the ALCOMD Extension Listing template.
It follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [1.0.0] - 2026-12-06

### Added

- A Material 3 extension directory with System, Light, and Dark color modes and English, Simplified Chinese, and Japanese localization.
- A listing generator that builds the site and writes the catalog index and one HTTPS installation index per extension.
- A live directory with Project and Workspace examples at version 1.0.0. GitHub Release provides both extension archives, their standalone package manifests, and a checksum file covering all four assets.
- GitHub workflows that build and verify a starter extension, publish assets from a matching stable version tag, and refresh the GitHub Pages directory.
- Optional Material 3 theme colors, light and dark images, and a toolbar link configured in source.json.

### Changed

- Use one generated app.js for the page interaction and build-time listing data, matching the VPM listing template.
- Display the newest stable version, or the latest prerelease when a stable version is unavailable.
- Show localized names and descriptions, author and license links, and keywords from the extension package metadata.
- Allow a package to supply LICENSE.md in place of the license field.

### Fixed

- Resolve namespaced stylesheet paths when collecting third-party license notices on Linux.
- Start Pages builds from the default branch after a release so the deployment honors default-branch protection.

[Unreleased]: https://github.com/ALCOMD/Template-Extension-Listing/compare/v1.0.0...main
[1.0.0]: https://github.com/ALCOMD/Template-Extension-Listing/releases/tag/v1.0.0
