# Demo extension source

The sample extensions use the no-op guest from the previous ALCOMD listing demo. The [guest source](https://github.com/ALCOMD/alcomd-vrchat-resources/tree/5147ebd3e46a34b509f6b525d461fd63814c9160/guest) and [component build tools](https://github.com/ALCOMD/alcomd-vrchat-resources/tree/5147ebd3e46a34b509f6b525d461fd63814c9160/tools) are licensed under AGPL-3.0-only. Each sample archive contains a manifest, the guest component, and its signature. The manifests declare no extension permissions.

The [demo fixture builder](https://github.com/ALCOMD/Template-Extension-Listing/tree/main/demos) packages the no-op guest and signs each example with a fresh disposable publisher key. The builder retains the signature and public key and discards the private key at the end of the signing process.
