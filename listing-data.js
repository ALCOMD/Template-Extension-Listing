export default {
    "name": "ALCOMD Extension Catalog Example",
    "description": "Example listing of ALCOMD extensions.",
    "publisher": "ALCOMD",
    "publisherUrl": "https://github.com/ALCOMD",
    "repositoryUrl": "https://github.com/ALCOMD/Template-Extension-Listing",
    "banner": "assets/banner.png",
    "extensions": [
        {
            "id": "com.vrclearn.alcomd.template-extension-listing.project",
            "displayName": "Project Extension Sample",
            "description": "Open ALCOMD from the catalog to review and install this sample extension.",
            "version": "1.0.0",
            "publisher": "VRCLearn",
            "sourceUrl": "https://alcomd.github.io/Template-Extension-Listing/sources/com.vrclearn.alcomd.template-extension-listing.project.json",
            "installUrl": "alcomd://extensions/add?url=https%3A%2F%2Falcomd.github.io%2FTemplate-Extension-Listing%2Fsources%2Fcom.vrclearn.alcomd.template-extension-listing.project.json",
            "downloadUrl": "https://github.com/ALCOMD/Template-Extension-Listing/releases/download/v1.0.0/com.vrclearn.alcomd.template-extension-listing.project-1.0.0.alcomdextension",
            "translations": {
                "zh-CN": {
                    "displayName": "\u9879\u76ee\u6269\u5c55\u793a\u4f8b",
                    "description": "\u4ece\u76ee\u5f55\u6253\u5f00 ALCOMD\uff0c\u67e5\u770b\u5e76\u5b89\u88c5\u8fd9\u4e2a\u793a\u4f8b\u6269\u5c55\u3002"
                },
                "ja-JP": {
                    "displayName": "\u30d7\u30ed\u30b8\u30a7\u30af\u30c8\u62e1\u5f35\u6a5f\u80fd\u306e\u30b5\u30f3\u30d7\u30eb",
                    "description": "\u30ab\u30bf\u30ed\u30b0\u304b\u3089 ALCOMD \u3092\u958b\u304d\u3001\u3053\u306e\u30b5\u30f3\u30d7\u30eb\u306e\u5185\u5bb9\u3092\u78ba\u8a8d\u3057\u3066\u30a4\u30f3\u30b9\u30c8\u30fc\u30eb\u3067\u304d\u307e\u3059\u3002"
                }
            }
        },
        {
            "id": "com.vrclearn.alcomd.template-extension-listing.workspace",
            "displayName": "Workspace Extension Sample",
            "description": "Copy the extension source URL and add this sample manually in ALCOMD.",
            "version": "1.0.0",
            "publisher": "VRCLearn",
            "sourceUrl": "https://alcomd.github.io/Template-Extension-Listing/sources/com.vrclearn.alcomd.template-extension-listing.workspace.json",
            "installUrl": "alcomd://extensions/add?url=https%3A%2F%2Falcomd.github.io%2FTemplate-Extension-Listing%2Fsources%2Fcom.vrclearn.alcomd.template-extension-listing.workspace.json",
            "downloadUrl": "https://github.com/ALCOMD/Template-Extension-Listing/releases/download/v1.0.0/com.vrclearn.alcomd.template-extension-listing.workspace-1.0.0.alcomdextension",
            "translations": {
                "zh-CN": {
                    "displayName": "\u5de5\u4f5c\u533a\u6269\u5c55\u793a\u4f8b",
                    "description": "\u590d\u5236\u6269\u5c55\u6e90\u5730\u5740\uff0c\u5728 ALCOMD \u4e2d\u624b\u52a8\u6dfb\u52a0\u8fd9\u4e2a\u793a\u4f8b\u6269\u5c55\u3002"
                },
                "ja-JP": {
                    "displayName": "\u30ef\u30fc\u30af\u30b9\u30da\u30fc\u30b9\u62e1\u5f35\u6a5f\u80fd\u306e\u30b5\u30f3\u30d7\u30eb",
                    "description": "\u62e1\u5f35\u6a5f\u80fd\u30bd\u30fc\u30b9\u306e URL \u3092\u30b3\u30d4\u30fc\u3057\u3066\u3001\u3053\u306e\u30b5\u30f3\u30d7\u30eb\u3092 ALCOMD \u306b\u624b\u52d5\u3067\u8ffd\u52a0\u3067\u304d\u307e\u3059\u3002"
                }
            }
        }
    ],
    "translations": {
        "zh-CN": {
            "name": "ALCOMD \u6269\u5c55\u76ee\u5f55\u793a\u4f8b",
            "description": "\u8fd9\u662f\u4e00\u4e2a ALCOMD \u6269\u5c55\u53d1\u5e03\u76ee\u5f55\u793a\u4f8b\u3002"
        },
        "ja-JP": {
            "name": "ALCOMD \u62e1\u5f35\u6a5f\u80fd\u30ab\u30bf\u30ed\u30b0\u306e\u30b5\u30f3\u30d7\u30eb",
            "description": "ALCOMD \u62e1\u5f35\u6a5f\u80fd\u3092\u63b2\u8f09\u3059\u308b\u914d\u5e03\u30ab\u30bf\u30ed\u30b0\u306e\u30b5\u30f3\u30d7\u30eb\u3067\u3059\u3002"
        }
    }
};
