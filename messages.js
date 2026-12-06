// English source keys and locale codes follow ALCOMD Desktop. Publisher text stays outside this catalog.
const messages = {
    'Color mode': { 'zh-CN': '颜色模式', 'ja-JP': 'カラーモード' },
    Language: { 'zh-CN': '界面语言(Language)', 'ja-JP': '言語設定(Language)' },
    System: { 'zh-CN': '跟随系统', 'ja-JP': 'システム設定' },
    Light: { 'zh-CN': '浅色', 'ja-JP': 'ライト' },
    Dark: { 'zh-CN': '深色', 'ja-JP': 'ダーク' },
    Close: { 'zh-CN': '关闭', 'ja-JP': '閉じる' },
    'Published by {publisher}': { 'zh-CN': '由 {publisher} 发布', 'ja-JP': '発行元：{publisher}' },
    'Extension listing': { 'zh-CN': '扩展目录', 'ja-JP': '拡張機能一覧' },
    'Search extensions': { 'zh-CN': '搜索扩展', 'ja-JP': '拡張機能を検索' },
    Extensions: { 'zh-CN': '扩展', 'ja-JP': '拡張機能' },
    Name: { 'zh-CN': '名称', 'ja-JP': '名前' },
    Actions: { 'zh-CN': '操作', 'ja-JP': '操作' },
    'No matching extensions.': { 'zh-CN': '没有匹配的扩展。', 'ja-JP': '一致する拡張機能がありません。' },
    Install: { 'zh-CN': '安装', 'ja-JP': 'インストール' },
    'Install {name} in ALCOMD': { 'zh-CN': '在 ALCOMD 中安装 {name}', 'ja-JP': 'ALCOMD で {name} をインストール' },
    'Details for {name}': { 'zh-CN': '查看 {name} 的详情', 'ja-JP': '{name} の詳細' },
    'More actions for {name}': { 'zh-CN': '{name} 的更多操作', 'ja-JP': '{name} のその他の操作' },
    'Extension information': { 'zh-CN': '扩展信息', 'ja-JP': '拡張機能情報' },
    Author: { 'zh-CN': '作者', 'ja-JP': '作者' },
    Keywords: { 'zh-CN': '关键词', 'ja-JP': 'キーワード' },
    License: { 'zh-CN': '许可证', 'ja-JP': 'ライセンス' },
    'View license': { 'zh-CN': '查看许可证', 'ja-JP': 'ライセンスを表示' },
    'Extension source URL': { 'zh-CN': '扩展源地址', 'ja-JP': '拡張ソースの URL' },
    Copy: { 'zh-CN': '复制', 'ja-JP': 'コピー' },
    'Copy URL': { 'zh-CN': '复制地址', 'ja-JP': 'URL をコピー' },
    'URL copied.': { 'zh-CN': '已复制地址。', 'ja-JP': 'URL をコピーしました。' },
    'Copy the selected source URL manually.': { 'zh-CN': '请手动复制已选中的扩展源地址。', 'ja-JP': '選択した拡張ソースの URL を手動でコピーしてください。' },
    'Download extension': { 'zh-CN': '下载扩展', 'ja-JP': '拡張機能をダウンロード' },
};

export function resolveLocale(selection, browserLocale = globalThis.navigator?.language ?? '') {
    if (selection === 'en-US' || selection === 'zh-CN' || selection === 'ja-JP') return selection;

    const language = browserLocale.replaceAll('_', '-').toLowerCase().split('-')[0];
    if (language === 'zh') return 'zh-CN';
    if (language === 'ja') return 'ja-JP';
    return 'en-US';
}

export function createTranslator(locale) {
    return (message, values) => {
        const pattern = messages[message]?.[locale] ?? message;
        return pattern.replace(/\{([a-zA-Z][a-zA-Z0-9]*)\}/g, (placeholder, name) => String(values?.[name] ?? placeholder));
    };
}
