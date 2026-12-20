# サンプルの掲載内容を確認する

[English](guide.en-US.md) · **日本語** · [한국어](guide.ko-KR.md) · [简体中文](guide.zh-CN.md) · [繁體中文](guide.zh-TW.md)

## 配布元を確認する

[source.json](../source.json) の `extensionRepos` にある 2 件の ID を次の一覧と照合します。各 URL は個別の拡張機能の `index.json` を指します。

- Discord Presence — `com.vrclearn.alcomd-discord-presence`
- VRChat Resources — `com.vrclearn.alcomd-vrchat-resources`

## 公開したサイトを確認する

[Build extension listing](../.github/workflows/build-listing.yml) が成功したら、[サイト](https://alcomd.github.io/Template-Extension-Listing/)で両方の拡張機能を探します。**Install** を選び、ALCOMD に表示される配布元 URL を `extensionRepos` の該当項目と照合します。

自分のサイトでは **Settings → Pages** で **GitHub Actions** を選択します。`siteUrl` に末尾が `/` の公開 HTTPS アドレスを指定し、`infoLink` と [website/](../website/) の画像を更新します。

[ALCOMD Extensions](README.ja-JP.md) · [開発ガイド](https://github.com/ALCOMD/Extension-Template-Docs/blob/main/ja-JP/README.md)
