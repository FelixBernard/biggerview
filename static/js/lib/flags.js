// Flags mark diary days (scope 'day') and meals (scope 'food'). color is the index in COLORS.

const flags = {day: [], food: []};

function load_flags(scope) {
    return post('/api/flags/list', {scope}).then(data => {
        flags[scope] = data.body.massage.flags;
    });
}

function find_flag(scope, id) {
    return flags[scope].find(flag => flag.id === id);
}

function known_flag_ids(scope, ids) {
    return ids.filter(id => find_flag(scope, id));
}

// a name, a color or a deleted flag affects everything shown, the pages redraw then
function flags_changed() {
    document.dispatchEvent(new Event('flags-changed'));
}

function flag_badge(flag) {
    const badge = Object.assign(document.createElement('span'), {className: 'flag', textContent: flag.name});
    badge.style.setProperty('--flag', COLORS[flag.color] ?? COLORS[0]);
    return badge;
}

function show_flags(element, scope, ids) {
    const badges = known_flag_ids(scope, ids).map(id => flag_badge(find_flag(scope, id)));
    element.replaceChildren(...(badges.length ? badges : [Object.assign(document.createElement('span'), {className: 'flag-empty', textContent: '+ Flag'})]));
}

// the badges of an entry as a button, a click opens the picker. save(ids) returns the API response.
// saves run one after another so that with fast clicking the last choice wins
function flag_cell(scope, item, save) {
    const button = Object.assign(document.createElement('button'), {type: 'button', className: 'flag-button'});
    let queue = Promise.resolve();
    show_flags(button, scope, item.flag_ids);
    button.onclick = (event) => open_flag_picker(event, scope, item.flag_ids, ids => {
        item.flag_ids = ids;
        show_flags(button, scope, ids);
        queue = queue.then(() => save(ids))
            .then(data => flash(button, data.body.status === 'ok'))
            .catch(() => flash(button, false));
    });
    return button;
}

// picker to tick and untick flags. Enter in the search field ticks the match or creates a new flag.
// on_change(ids) runs after every change
function open_flag_picker(event, scope, selected, on_change) {
    const chosen = new Set(known_flag_ids(scope, selected));
    const picker = Object.assign(document.createElement('div'), {className: 'menu flag-picker'});
    const input = Object.assign(document.createElement('input'), {className: 'picker-input', placeholder: 'Suchen oder neu anlegen', maxLength: 40});
    const list = Object.assign(document.createElement('div'), {className: 'picker-list'});
    picker.append(input, list);

    function toggle(flag) {
        chosen.has(flag.id) ? chosen.delete(flag.id) : chosen.add(flag.id);
        on_change([...chosen]);
        render();
        list.querySelector(`[data-id="${flag.id}"]`)?.focus();
    }

    function create(name) {
        post('/api/flags/create', {scope, name}).then(data => {
            if (data.body.status !== 'ok') {
                flash(input, false);
                return;
            }
            const flag = data.body.massage.flag;
            if (!find_flag(scope, flag.id)) {
                flags[scope].push({...flag, count: 0});
                flags[scope].sort((a, b) => a.name.localeCompare(b.name, 'de'));
            }
            input.value = '';
            chosen.has(flag.id) ? render() : toggle(flag);
            input.focus({preventScroll: true});
        });
    }

    function row(flag) {
        const item = Object.assign(document.createElement('button'), {className: 'menu-item'});
        item.dataset.id = flag.id;
        item.innerHTML = `<span class="picker-check">${chosen.has(flag.id) ? icon('check', 14) : ''}</span>`;
        item.append(flag_badge(flag));
        item.onclick = () => toggle(flag);
        const more = Object.assign(document.createElement('button'), {className: 'picker-more', innerHTML: icon('dots', 14)});
        more.setAttribute('aria-label', 'Flag bearbeiten');
        more.onclick = () => {
            picker.replaceChildren(flag_editor(scope, flag, () => {
                if (!find_flag(scope, flag.id) && chosen.delete(flag.id)) on_change([...chosen]);
                picker.replaceChildren(input, list);
                render();
                input.focus({preventScroll: true});
            }));
            picker.querySelector('input').focus({preventScroll: true});
        };
        const element = Object.assign(document.createElement('div'), {className: 'picker-row'});
        element.append(item, more);
        return element;
    }

    function render() {
        const query = input.value.trim().toLowerCase();
        list.replaceChildren(...flags[scope].filter(flag => flag.name.toLowerCase().includes(query)).map(row));
        if (query && !flags[scope].some(flag => flag.name.toLowerCase() === query)) {
            const add = Object.assign(document.createElement('button'), {className: 'menu-item', innerHTML: icon('plus', 14) + '<span></span><span class="menu-hint">Enter</span>'});
            add.children[1].textContent = `„${input.value.trim()}“ anlegen`;
            add.onclick = () => create(input.value.trim());
            list.append(add);
        }
        if (!flags[scope].length && !query) {
            list.append(Object.assign(document.createElement('div'), {className: 'menu-info', textContent: 'Noch keine Flags. Namen eintippen und Enter drücken.'}));
        }
    }

    input.oninput = render;
    input.onkeydown = (e) => {
        if (e.key !== 'Enter' || !input.value.trim()) return;
        e.preventDefault();
        const name = input.value.trim();
        const existing = flags[scope].find(flag => flag.name.toLowerCase() === name.toLowerCase());
        if (!existing) return create(name);
        input.value = '';
        toggle(existing);
        input.focus({preventScroll: true});
    };
    render();
    open_popup(event, picker);
    input.focus({preventScroll: true});
}

// name, color and deleting of a flag. done() runs after going back or deleting
function flag_editor(scope, flag, done, back_label = 'Zurück') {
    return item_editor({
        item: flag,
        max_length: 40,
        back_label,
        done,
        save: (changes) => post('/api/flags/update', {id: flag.id, ...changes}),
        changed: flags_changed,
        remove_hint: flag.count ? `${flag.count}× benutzt` : '',
        remove_question: flag.count ? `„${flag.name}“ löschen? Es wird von ${flag.count} Einträgen entfernt.` : '',
        remove: () => post('/api/flags/delete', {id: flag.id}).then(data => {
            if (data.body.status !== 'ok') return false;
            flags[scope] = flags[scope].filter(other => other.id !== flag.id);
            flags_changed();
            return true;
        }),
    });
}

// the editor as its own popup, e.g. from a list of all flags
function open_flag_editor(event, scope, flag) {
    const popup = Object.assign(document.createElement('div'), {className: 'menu item-popup'});
    popup.appendChild(flag_editor(scope, flag, close_menu, 'Schließen'));
    open_popup(event, popup);
    popup.querySelector('input').focus({preventScroll: true});
}
