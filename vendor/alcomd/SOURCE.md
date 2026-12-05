# ALCOMD DesktopList source

The template builds the ALCOMD desktop application's `DesktopList` from the immutable [ALCOMD commit `e80b11ca0dacb7aaecfd4e6c16454964df1f18ee`](https://github.com/ALCOMD/ALCOMD/tree/e80b11ca0dacb7aaecfd4e6c16454964df1f18ee), licensed under AGPL-3.0-only.

- `DesktopList.tsx`, `ScrollArea.tsx`, and `LoadingState.tsx` are the unmodified files under `apps/alcomd-gui/src/`.
- `scrollbars.ts` and `scrollbars.css` are the unmodified files under `packages/alcomd-ui/src/`.
- `upstream-list.css` is the unmodified section of `apps/alcomd-gui/src/styles.css` beginning with `.desktop-list-viewport {` and ending after `.desktop-list tbody tr:hover`. The last rules outside that section target individual application pages.
- `host.css` provides the list's theme variables from `packages/alcomd-ui/src/theme.css` and `apps/alcomd-gui/src/styles.css`. The template supplies its own English translation and small host bindings for the Material buttons, icons, and progress indicator.

React, React DOM, and OverlayScrollbars use the same locked MIT-licensed versions as the desktop app. They are bundled at build time. Core and Tauri are outside the component's dependency graph. `OverlayScrollbars-2.17.0.LICENSE` is the [license at its upstream release tag](https://github.com/KingSora/OverlayScrollbars/blob/v2.17.0/LICENSE), which the npm tarball omits.

The two sort icons are unchanged from `packages/alcomd-ui/assets/material-symbols/20/`. They are Google Material Symbols Rounded, licensed under Apache-2.0, pinned by ALCOMD to [Google commit `e083cc60a0828fdd3b404cea0cb8a5b900e9c23e`](https://github.com/google/material-design-icons/tree/e083cc60a0828fdd3b404cea0cb8a5b900e9c23e). The Apache-2.0 license text is included with the Material Web notices below.

The listing toolbar uses the same icon artwork as the [ALCOMD website header](https://github.com/ALCOMD/ALCOMD-Website/blob/main/src/components/AppHeader.astro). Translate, Contrast, Light Mode, and Dark Mode are [Google Material Symbols Rounded](https://github.com/google/material-design-icons), distributed under Apache-2.0. The [GitHub icon](https://fontawesome.com/icons/github?f=brands&s=solid) is by Fonticons, Inc., under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The SVG artwork is unchanged and embedded as symbols.

The website link uses the Google Material Symbols Rounded [`language` icon](https://github.com/google/material-design-icons/blob/e083cc60a0828fdd3b404cea0cb8a5b900e9c23e/symbols/web/language/materialsymbolsrounded/language_24px.svg), under Apache-2.0.

The build-time palette uses the unmodified `packages/alcomd-ui/src/theme.ts` from [ALCOMD desktop commit `c6fc842173dd145c308698f9609938d5abe7de8a`](https://github.com/ALCOMD/ALCOMD/blob/c6fc842173dd145c308698f9609938d5abe7de8a/packages/alcomd-ui/src/theme.ts). It uses the desktop's Material Color Utilities 0.4.0 (Apache-2.0) to generate static CSS.
