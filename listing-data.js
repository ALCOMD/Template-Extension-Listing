export default {
    "name": "ALCOMD Extension Listing Demo",
    "description": "Explore two sample extensions. Both have signed releases and perform no actions in ALCOMD.",
    "publisher": "ALCOMD",
    "publisherUrl": "https://github.com/ALCOMD",
    "repositoryUrl": "https://github.com/ALCOMD/Template-Extension-Listing",
    "banner": "assets/banner.png",
    "extensions": [
        {
            "id": "com.vrclearn.alcomd-listing-demo.project-notes",
            "displayName": "Example Project Notes",
            "description": "A sample project extension with two signed releases for trying version selection.",
            "category": "Project tools",
            "publisher": "VRCLearn",
            "publisherFingerprint": "ed25519-sha256:cd406f44117cc4e12ad5b30ea5166a3667453f3e2595b48a5817f43d46bc71d1",
            "sourceUrl": "https://alcomd.github.io/Template-Extension-Listing/sources/com.vrclearn.alcomd-listing-demo.project-notes.json",
            "installUrl": "alcomd://extensions/add?url=https%3A%2F%2Falcomd.github.io%2FTemplate-Extension-Listing%2Fsources%2Fcom.vrclearn.alcomd-listing-demo.project-notes.json",
            "downloadUrl": "https://alcomd.github.io/Template-Extension-Listing/assets/com.vrclearn.alcomd-listing-demo.project-notes-0.2.0.alcomdextension"
        },
        {
            "id": "com.vrclearn.alcomd-listing-demo.workspace-tools",
            "displayName": "Example Workspace Tools",
            "description": "A sample workspace extension for trying installation from a different source.",
            "category": "Workspace",
            "publisher": "VRCLearn",
            "publisherFingerprint": "ed25519-sha256:41a61f60f660c8e6e5c0851f4efa6302afc186c6db181b0fe14d78a11efb08a0",
            "sourceUrl": "https://alcomd.github.io/Template-Extension-Listing/sources/com.vrclearn.alcomd-listing-demo.workspace-tools.json",
            "installUrl": "alcomd://extensions/add?url=https%3A%2F%2Falcomd.github.io%2FTemplate-Extension-Listing%2Fsources%2Fcom.vrclearn.alcomd-listing-demo.workspace-tools.json",
            "downloadUrl": "https://alcomd.github.io/Template-Extension-Listing/assets/com.vrclearn.alcomd-listing-demo.workspace-tools-0.1.0.alcomdextension"
        }
    ]
};
