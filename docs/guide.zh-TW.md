# 驗證範例目錄

[English](guide.en-US.md) · [日本語](guide.ja-JP.md) · [한국어](guide.ko-KR.md) · [简体中文](guide.zh-CN.md) · **繁體中文**

## 核對擴充功能來源

開啟 [source.json](../source.json)，將 `extensionRepos` 的兩個項目與下列 ID 比對。每個網址都指向單一擴充功能的 `index.json`。

- Discord Presence — `com.vrclearn.alcomd-discord-presence`
- VRChat Resources — `com.vrclearn.alcomd-vrchat-resources`

## 檢查已發布的目錄

[Build extension listing](../.github/workflows/build-listing.yml) 成功後，開啟[目錄](https://alcomd.github.io/Template-Extension-Listing/)，找到這兩個擴充功能。點選「安裝」，將 ALCOMD 顯示的來源網址與 `extensionRepos` 中的對應項目比對。

建立自己的目錄時，請在 **Settings → Pages** 選擇 **GitHub Actions**，將 `siteUrl` 設為以 `/` 結尾的公開 HTTPS 網址，並更新 `infoLink` 和 [website/](../website/) 中的圖片。

[ALCOMD Extensions](README.zh-TW.md) · [開發指南](https://github.com/ALCOMD/Extension-Template-Docs/blob/main/zh-TW/README.md)
