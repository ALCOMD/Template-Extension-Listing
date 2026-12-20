# 예제 목록 확인

[English](guide.en-US.md) · [日本語](guide.ja-JP.md) · **한국어** · [简体中文](guide.zh-CN.md) · [繁體中文](guide.zh-TW.md)

## 소스 확인

[source.json](../source.json)의 `extensionRepos`에 있는 두 항목을 아래 ID와 비교하세요. 각 URL은 개별 확장의 `index.json`을 가리킵니다.

- Discord Presence — `com.vrclearn.alcomd-discord-presence`
- VRChat Resources — `com.vrclearn.alcomd-vrchat-resources`

## 게시된 목록 확인

[Build extension listing](../.github/workflows/build-listing.yml)이 성공하면 [목록](https://alcomd.github.io/Template-Extension-Listing/)에서 두 확장을 찾으세요. **Install**을 선택한 뒤 ALCOMD에 표시된 소스 URL이 `extensionRepos`의 해당 항목과 일치하는지 확인하세요.

자신의 목록을 만들 때는 **Settings → Pages**에서 **GitHub Actions**를 선택하세요. `siteUrl`을 끝에 `/`가 있는 공개 HTTPS 주소로 설정하고 `infoLink`와 [website/](../website/)의 이미지를 수정하세요.

[ALCOMD Extensions](README.ko-KR.md) · [개발자 가이드](https://github.com/ALCOMD/Extension-Template-Docs/blob/main/ko-KR/README.md)
