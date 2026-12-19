// Menüs und Popups, die sich beim Klick auf ein Element öffnen.
// open_menu items: [{label, icon, hint, danger, action}], {info} als reine Textzeile oder 'separator'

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
    link: '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7"/><path d="M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>'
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

// legt ein Element als Popup an den Klickpunkt, bei Tastatur an das Element, und hält es im Fenster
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

// Name, Farbe und Löschen eines Eintrags mit Farbe (Flags, Skills). done() kommt nach Zurück oder Löschen.
// save(changes) und remove() schicken die Änderung ab: save gibt die Antwort der API zurück, remove ob es geklappt hat.
// changed() kommt nach jedem Speichern, extra sind weitere Menüpunkte {label, icon, action} vor Löschen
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

// Knopf am Zeilenende, öffnet beim Klick das Menü; Rechtsklick auf die Zeile ebenso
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

// ein Ziel, das nicht mehr im Dokument hängt, wurde gerade neu gezeichnet (z.B. in der Flag-Auswahl) und zählt nicht als Klick daneben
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
// beim Tippen in einem Popup (z.B. Flag-Auswahl) scrollt das Handy oder die Tastatur ändert die Größe, dann offen lassen
function close_menu_unless_typing() {
    if (!open_menu_element?.contains(document.activeElement) || document.activeElement.tagName !== 'INPUT') close_menu();
}
window.addEventListener('scroll', close_menu_unless_typing);
window.addEventListener('resize', close_menu_unless_typing);
