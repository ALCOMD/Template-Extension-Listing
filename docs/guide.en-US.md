# Verify the example directory

**English** · [日本語](guide.ja-JP.md) · [한국어](guide.ko-KR.md) · [简体中文](guide.zh-CN.md) · [繁體中文](guide.zh-TW.md)

## Check the sources

Open [source.json](../source.json) and compare the two entries in `extensionRepos` with the IDs below. Each URL points to an individual extension’s `index.json`.

- Discord Presence — `com.vrclearn.alcomd-discord-presence`
- VRChat Resources — `com.vrclearn.alcomd-vrchat-resources`

## Check the published directory

After [Build extension listing](../.github/workflows/build-listing.yml) succeeds, open the [directory](https://alcomd.github.io/Template-Extension-Listing/) and find both extensions. Choose **Install** and check the source URL in ALCOMD against the corresponding entry in `extensionRepos`.

For your own directory, select **GitHub Actions** under **Settings → Pages**. Set `siteUrl` to the published HTTPS address with a trailing slash. Update `infoLink` and the images in [website/](../website/).

[ALCOMD Extensions](../README.md) · [Developer guide](https://github.com/ALCOMD/Extension-Template-Docs/blob/main/en-US/README.md)
