// Flags markieren Diary-Tage (scope 'day') und Mahlzeiten (scope 'food').
// color ist der Index in FLAG_COLORS, die Anzahl muss zu FLAG_COLOR_COUNT in sql/sql.py passen.

const FLAG_COLORS = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];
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

// Name, Farbe oder ein gelöschtes Flag betreffen alle Anzeigen, die Seiten zeichnen dann neu
function flags_changed() {
    document.dispatchEvent(new Event('flags-changed'));
}

function flag_badge(flag) {
    const badge = Object.assign(document.createElement('span'), {className: 'flag', textContent: flag.name});
    badge.style.setProperty('--flag', FLAG_COLORS[flag.color] ?? FLAG_COLORS[0]);
    return badge;
}

function show_flags(element, scope, ids) {
    const badges = known_flag_ids(scope, ids).map(id => flag_badge(find_flag(scope, id)));
    element.replaceChildren(...(badges.length ? badges : [Object.assign(document.createElement('span'), {className: 'flag-empty', textContent: '+ Flag'})]));
}

// Badges eines Eintrags als Knopf, Klick öffnet die Auswahl. save(ids) gibt die Antwort der API zurück.
// Gespeichert wird nacheinander, damit bei schnellem Klicken die letzte Auswahl gewinnt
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

// Auswahl zum An- und Abhaken. Enter im Suchfeld hakt den Treffer an oder legt ein neues Flag an.
// on_change(ids) kommt nach jeder Änderung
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

// Name, Farbe und Löschen eines Flags. done() kommt nach Zurück oder Löschen
function flag_editor(scope, flag, done, back_label = 'Zurück') {
    const editor = Object.assign(document.createElement('div'), {className: 'flag-editor'});

    const back = Object.assign(document.createElement('button'), {className: 'menu-item', innerHTML: icon('back', 14) + '<span></span>'});
    back.children[1].textContent = back_label;
    back.onclick = done;

    const name = Object.assign(document.createElement('input'), {className: 'picker-input', value: flag.name, maxLength: 40});
    const message = Object.assign(document.createElement('div'), {className: 'menu-info'});
    const rename = () => {
        if (name.value.trim() === flag.name) return;
        update_flag(flag, {name: name.value.trim()}, name, message);
    };
    name.onchange = rename;
    name.onkeydown = (e) => {
        if (e.key === 'Enter') rename();
    };

    const swatches = Object.assign(document.createElement('div'), {className: 'swatches'});
    FLAG_COLORS.forEach((color, index) => {
        const swatch = Object.assign(document.createElement('button'), {className: 'swatch' + (flag.color === index ? ' active' : '')});
        swatch.style.setProperty('--flag', color);
        swatch.setAttribute('aria-label', `Farbe ${index + 1}`);
        swatch.onclick = () => update_flag(flag, {color: index}, swatch, message).then(ok => {
            if (!ok) return;
            swatches.querySelector('.active')?.classList.remove('active');
            swatch.classList.add('active');
        });
        swatches.appendChild(swatch);
    });

    const remove = Object.assign(document.createElement('button'), {className: 'menu-item danger', innerHTML: icon('trash', 14) + '<span>Löschen</span>'});
    if (flag.count) remove.insertAdjacentHTML('beforeend', `<span class="menu-hint">${flag.count}× benutzt</span>`);
    remove.onclick = () => {
        if (flag.count && !confirm(`„${flag.name}“ löschen? Es wird von ${flag.count} Einträgen entfernt.`)) return;
        post('/api/flags/delete', {id: flag.id}).then(data => {
            if (data.body.status !== 'ok') {
                flash(remove, false);
                return;
            }
            flags[scope] = flags[scope].filter(other => other.id !== flag.id);
            flags_changed();
            done();
        });
    };

    editor.append(back, Object.assign(document.createElement('div'), {className: 'menu-separator'}), name, swatches, message, remove);
    return editor;
}

// Editor als eigenes Popup, z.B. aus einer Liste aller Flags
function open_flag_editor(event, scope, flag) {
    const popup = Object.assign(document.createElement('div'), {className: 'menu flag-picker'});
    popup.appendChild(flag_editor(scope, flag, close_menu, 'Schließen'));
    open_popup(event, popup);
    popup.querySelector('input').focus({preventScroll: true});
}

function update_flag(flag, changes, element, message) {
    return post('/api/flags/update', {id: flag.id, ...changes}).then(data => {
        const ok = data.body.status === 'ok';
        flash(element, ok);
        message.textContent = ok ? '' : data.body.massage;
        if (ok) {
            Object.assign(flag, changes);
            flags_changed();
        }
        return ok;
    });
}
