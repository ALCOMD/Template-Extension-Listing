import './material.js';
import listing from './listing-data.js';

const source = document.querySelector('#source-url');
const help = document.querySelector('#install-help');
const details = document.querySelector('#extension-details');
const detailsSource = document.querySelector('#details-source');
const menu = document.querySelector('#extension-menu');
const download = document.querySelector('#download-extension');
const results = document.querySelector('#extension-rows');
const template = document.querySelector('#extension-row');

function setText(parent, selector, text) {
    const element = parent.querySelector(selector);
    element.textContent = text;
    element.hidden = !text;
}

function showDetails(extension) {
    setText(details, '#details-title', extension.displayName);
    setText(details, '#details-description', extension.description);
    setText(details, '#details-id', extension.id);
    setText(details, '#details-publisher', extension.publisher);
    setText(details, '#details-fingerprint', extension.publisherFingerprint);
    detailsSource.value = extension.sourceUrl;
    document.querySelector('#details-status').textContent = '';
    details.show();
}

menu.addEventListener('closed', () => menu.anchorElement?.setAttribute('aria-expanded', 'false'));

const rows = listing.extensions.map(extension => {
    const row = template.content.firstElementChild.cloneNode(true);
    setText(row, '.extension-name', extension.displayName);
    setText(row, '.extension-description', extension.description);
    setText(row, '.extension-id', extension.id);
    setText(row, '.extension-type', extension.category);

    const install = row.querySelector('.install-extension');
    install.setAttribute('href', extension.installUrl);
    install.setAttribute('aria-label', `Install ${extension.displayName} in ALCOMD`);

    const info = row.querySelector('.show-details');
    info.setAttribute('aria-label', `Details for ${extension.displayName}`);
    info.addEventListener('click', () => showDetails(extension));

    const more = row.querySelector('.show-menu');
    more.setAttribute('aria-label', `More actions for ${extension.displayName}`);
    more.addEventListener('click', () => {
        download.href = extension.downloadUrl;
        menu.anchorElement = more;
        more.setAttribute('aria-expanded', 'true');
        menu.show();
    });

    results.append(row);
    return { row, name: extension.displayName.toLowerCase(), id: extension.id.toLowerCase() };
});

const search = document.querySelector('#extension-search');
const empty = document.querySelector('#no-results');
search.addEventListener('input', () => {
    const query = search.value.trim().toLowerCase();
    let matches = 0;
    for (const { row, name, id } of rows) {
        row.hidden = !name.includes(query) && !id.includes(query);
        if (!row.hidden) matches++;
    }
    empty.hidden = matches > 0;
});

document.querySelector('#open-help').addEventListener('click', () => help.show());
for (const dialog of [help, details]) {
    dialog.querySelector('[data-close]').addEventListener('click', () => dialog.close());
}

function setupCopy(button, field, status) {
    let reset;
    document.querySelector(button).addEventListener('click', async () => {
        clearTimeout(reset);
        const feedback = document.querySelector(status);
        try {
            await navigator.clipboard.writeText(field.value);
            feedback.textContent = 'URL copied.';
        } catch {
            field.select();
            feedback.textContent = 'Copy the selected source URL manually.';
        }
        reset = setTimeout(() => { feedback.textContent = ''; }, 5000);
    });
}

setupCopy('#copy-source', source, '#copy-status');
setupCopy('#copy-help-source', document.querySelector('#help-source'), '#help-status');
setupCopy('#copy-details-source', detailsSource, '#details-status');
