// Menus and popups that open on a click on an element.
// open_menu items: [{label, icon, hint, danger, action}], {info} as a plain text line or 'separator'

const ICONS = {
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    open: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    chart: '<path d="M3 3v18h18"/><circle cx="9" cy="14" r="1.5"/><circle cx="14" cy="9" r="1.5"/><circle cx="18" cy="13" r="1.5"/>',
    dots: '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    plus: '<path d="M12 5v14"/><path d="M5 12h14"/>',
    back: '<path d="m15 18-6-6 6-6"/>',
    archive: '<rect x="2" y="3" width="20" height="5" rx="1"/><path d="M4 8v11a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8"/><path d="M10 12h4"/>',
    link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>',
    logout: '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5"/><path d="M21 12H9"/>'
};

function icon(name, size = 16) {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</svg>`;
}

let open_menu_element = null;

function close_menu() {
    if (open_menu_element) {
        open_menu_element.remove();
        open_menu_element = null;
    }
}

// places an element as a popup at the click point, with the keyboard at the element, and keeps it inside the window
function open_popup(event, element) {
    event.preventDefault();
    event.stopPropagation();
    close_menu();
    document.body.appendChild(element);

    const anchor = event.clientX || event.clientY ? {x: event.clientX, y: event.clientY} : event.currentTarget.getBoundingClientRect();
    const x = Math.min(anchor.x, window.innerWidth - element.offsetWidth - 8);
    const y = anchor.y + element.offsetHeight > window.innerHeight - 8 ? anchor.y - element.offsetHeight : anchor.y;
    element.style.left = `${Math.max(8, x)}px`;
    element.style.top = `${Math.max(8, y)}px`;
    open_menu_element = element;
}

function open_menu(event, items) {
    const menu = document.createElement('div');
    menu.className = 'menu';
    menu.setAttribute('role', 'menu');
    items.forEach(item => {
        if (item === 'separator') {
            menu.appendChild(Object.assign(document.createElement('div'), {className: 'menu-separator'}));
            return;
        }
        if (item.info) {
            menu.appendChild(Object.assign(document.createElement('div'), {className: 'menu-info', textContent: item.info}));
            return;
        }
        const button = document.createElement('button');
        button.className = 'menu-item' + (item.danger ? ' danger' : '');
        button.setAttribute('role', 'menuitem');
        button.innerHTML = (item.icon ? icon(item.icon) : '') + '<span></span>' + (item.hint ? `<span class="menu-hint">${item.hint}</span>` : '');
        button.children[item.icon ? 1 : 0].textContent = item.label;
        button.onclick = () => {
            close_menu();
            item.action();
        };
        menu.appendChild(button);
    });
    open_popup(event, menu);
    menu.querySelector('.menu-item')?.focus();
}

// name, color and deleting of an item with a color (flags, skills). done() runs after going back or deleting.
// save(changes) and remove() send the change: save returns the API response, remove whether it worked.
// changed() runs after every save, extra are more menu items {label, icon, action} before delete
function item_editor({item, max_length, save, changed, remove, remove_hint = '', remove_question = '', extra = [], back_label = 'Zurück', done}) {
    const editor = Object.assign(document.createElement('div'), {className: 'item-editor'});
    const message = Object.assign(document.createElement('div'), {className: 'menu-info'});
    const button = (label, icon_name, action, danger = false) => {
        const element = Object.assign(document.createElement('button'), {className: 'menu-item' + (danger ? ' danger' : ''), innerHTML: icon(icon_name, 14) + '<span></span>'});
        element.children[1].textContent = label;
        element.onclick = action;
        return element;
    };
    const apply = (changes, element) => save(changes).then(data => {
        const ok = data.body.status === 'ok';
        flash(element, ok);
        message.textContent = ok ? '' : data.body.massage;
        if (ok) {
            Object.assign(item, changes);
            changed();
        }
        return ok;
    });

    const name = Object.assign(document.createElement('input'), {className: 'picker-input', value: item.name, maxLength: max_length});
    const rename = () => {
        if (name.value.trim() !== item.name) apply({name: name.value.trim()}, name);
    };
    name.onchange = rename;
    name.onkeydown = (e) => {
        if (e.key === 'Enter') rename();
    };

    const swatches = Object.assign(document.createElement('div'), {className: 'swatches'});
    COLORS.forEach((color, index) => {
        const swatch = Object.assign(document.createElement('button'), {className: 'swatch' + (item.color === index ? ' active' : '')});
        swatch.style.setProperty('--flag', color);
        swatch.setAttribute('aria-label', `Farbe ${index + 1}`);
        swatch.onclick = () => apply({color: index}, swatch).then(ok => {
            if (!ok) return;
            swatches.querySelector('.active')?.classList.remove('active');
            swatch.classList.add('active');
        });
        swatches.appendChild(swatch);
    });

    const remove_button = button('Löschen', 'trash', () => {
        if (remove_question && !confirm(remove_question)) return;
        remove().then(ok => ok ? done() : flash(remove_button, false));
    }, true);
    if (remove_hint) remove_button.insertAdjacentHTML('beforeend', `<span class="menu-hint">${remove_hint}</span>`);

    editor.append(button(back_label, 'back', done), Object.assign(document.createElement('div'), {className: 'menu-separator'}),
        name, swatches, message, ...extra.map(entry => button(entry.label, entry.icon, entry.action)), remove_button);
    return editor;
}

// button at the end of a row, a click opens the menu; so does a right click on the row
function add_row_menu(row, items) {
    const button = document.createElement('button');
    button.innerHTML = icon('dots');
    button.setAttribute('aria-label', 'Menü');
    button.onclick = (event) => open_menu(event, items);
    const cell = row.insertCell();
    cell.className = 'row-handle';
    cell.appendChild(button);
    row.addEventListener('contextmenu', (event) => open_menu(event, items));
}

// a target that is no longer in the document was just redrawn (e.g. in the flag picker) and is no click outside
document.addEventListener('click', (event) => {
    if (open_menu_element && event.target.isConnected && !open_menu_element.contains(event.target)) close_menu();
});
document.addEventListener('keydown', (event) => {
    if (!open_menu_element) return;
    const items = [...open_menu_element.querySelectorAll('.menu-item')];
    const index = items.indexOf(document.activeElement);
    if (event.key === 'Escape') close_menu();
    if (event.key === 'ArrowDown') { event.preventDefault(); items[(index + 1) % items.length].focus(); }
    if (event.key === 'ArrowUp') { event.preventDefault(); items[(index - 1 + items.length) % items.length].focus(); }
});
// typing in a popup (e.g. the flag picker) scrolls the phone or the keyboard resizes the window, keep it open then
function close_menu_unless_typing() {
    if (!open_menu_element?.contains(document.activeElement) || document.activeElement.tagName !== 'INPUT') close_menu();
}
window.addEventListener('scroll', close_menu_unless_typing);
window.addEventListener('resize', close_menu_unless_typing);

// info buttons (templates/main/parts/info.html): the text shows on hover and keyboard focus, a click or tap keeps it open
const info_popup = Object.assign(document.createElement('div'), {className: 'info-popup', id: 'info-popup'});
info_popup.setAttribute('role', 'tooltip');
let info_button = null;
let info_pinned = false;

function show_info(button, pinned = false) {
    hide_info();
    info_button = button;
    info_pinned = pinned;
    info_popup.textContent = button.dataset.info;
    document.body.appendChild(info_popup);
    const rect = button.getBoundingClientRect();
    const x = Math.min(rect.left, window.innerWidth - info_popup.offsetWidth - 8);
    const above = rect.bottom + 6 + info_popup.offsetHeight > window.innerHeight - 8 && rect.top > info_popup.offsetHeight + 14;
    info_popup.style.left = `${Math.max(8, x) + window.scrollX}px`;
    info_popup.style.top = `${(above ? rect.top - 6 - info_popup.offsetHeight : rect.bottom + 6) + window.scrollY}px`;
    button.classList.add('active');
    button.setAttribute('aria-expanded', 'true');
    button.setAttribute('aria-describedby', 'info-popup');
}

function hide_info() {
    if (!info_button) return;
    info_button.classList.remove('active');
    info_button.setAttribute('aria-expanded', 'false');
    info_button.removeAttribute('aria-describedby');
    info_popup.remove();
    info_button = null;
}

function setup_info(button) {
    button.innerHTML = icon('info', 15);
    button.setAttribute('aria-expanded', 'false');
}

document.querySelectorAll('.info').forEach(setup_info);
document.addEventListener('pointerover', (event) => {
    const button = event.target.closest?.('.info');
    if (button && event.pointerType === 'mouse' && !info_pinned) show_info(button);
});
document.addEventListener('pointerout', (event) => {
    if (event.pointerType === 'mouse' && !info_pinned && info_button && !info_button.contains(event.relatedTarget)) hide_info();
});
document.addEventListener('focusin', (event) => {
    if (event.target.matches('.info:focus-visible') && !info_pinned) show_info(event.target);
});
document.addEventListener('focusout', (event) => {
    if (event.target === info_button && !info_pinned) hide_info();
});
document.addEventListener('click', (event) => {
    const button = event.target.closest('.info');
    if (button) {
        button === info_button && info_pinned ? hide_info() : show_info(button, true);
    } else if (info_button && !info_popup.contains(event.target)) {
        hide_info();
    }
});
document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') hide_info();
});
window.addEventListener('resize', hide_info);
