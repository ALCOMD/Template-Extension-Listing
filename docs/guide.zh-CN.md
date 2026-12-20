# 验证示例目录

[English](guide.en-US.md) · [日本語](guide.ja-JP.md) · [한국어](guide.ko-KR.md) · **简体中文** · [繁體中文](guide.zh-TW.md)

## 核对扩展来源

打开 [source.json](../source.json)，将 `extensionRepos` 中的两项与下列 ID 对照。每个地址都指向单个扩展的 `index.json`。

- Discord Presence — `com.vrclearn.alcomd-discord-presence`
- VRChat Resources — `com.vrclearn.alcomd-vrchat-resources`

## 检查已发布的目录

[Build extension listing](../.github/workflows/build-listing.yml) 成功后，打开[目录](https://alcomd.github.io/Template-Extension-Listing/)，找到这两个扩展。点击「安装」，将 ALCOMD 显示的来源地址与 `extensionRepos` 中的对应条目进行比对。

创建自己的目录时，在 **Settings → Pages** 选择 **GitHub Actions**，将 `siteUrl` 设为以 `/` 结尾的公开 HTTPS 地址，并更新 `infoLink` 和 [website/](../website/) 中的图片。

[ALCOMD Extensions](README.zh-CN.md) · [开发指南](https://github.com/ALCOMD/Extension-Template-Docs/blob/main/zh-CN/README.md)
