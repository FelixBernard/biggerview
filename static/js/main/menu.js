// Menü, das sich beim Klick auf ein Element öffnet.
// items: [{label, icon, hint, danger, action}], {info} als reine Textzeile oder 'separator'

const ICONS = {
    edit: '<path d="M12 20h9"/><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"/>',
    trash: '<path d="M3 6h18"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/><path d="M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/>',
    copy: '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    open: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
    chart: '<path d="M3 3v18h18"/><circle cx="9" cy="14" r="1.5"/><circle cx="14" cy="9" r="1.5"/><circle cx="18" cy="13" r="1.5"/>',
    dots: '<circle cx="12" cy="5" r="1"/><circle cx="12" cy="12" r="1"/><circle cx="12" cy="19" r="1"/>'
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

function open_menu(event, items) {
    event.preventDefault();
    event.stopPropagation();
    close_menu();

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
    document.body.appendChild(menu);

    // am Klickpunkt öffnen, bei Tastatur am Element, und im Fenster halten
    const anchor = event.clientX || event.clientY ? {x: event.clientX, y: event.clientY} : event.currentTarget.getBoundingClientRect();
    const x = Math.min(anchor.x, window.innerWidth - menu.offsetWidth - 8);
    const y = anchor.y + menu.offsetHeight > window.innerHeight - 8 ? anchor.y - menu.offsetHeight : anchor.y;
    menu.style.left = `${Math.max(8, x)}px`;
    menu.style.top = `${Math.max(8, y)}px`;
    open_menu_element = menu;
    menu.querySelector('.menu-item')?.focus();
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

document.addEventListener('click', (event) => {
    if (open_menu_element && !open_menu_element.contains(event.target)) close_menu();
});
document.addEventListener('keydown', (event) => {
    if (!open_menu_element) return;
    const items = [...open_menu_element.querySelectorAll('.menu-item')];
    const index = items.indexOf(document.activeElement);
    if (event.key === 'Escape') close_menu();
    if (event.key === 'ArrowDown') { event.preventDefault(); items[(index + 1) % items.length].focus(); }
    if (event.key === 'ArrowUp') { event.preventDefault(); items[(index - 1 + items.length) % items.length].focus(); }
});
window.addEventListener('scroll', close_menu);
window.addEventListener('resize', close_menu);
