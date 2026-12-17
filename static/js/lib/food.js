// Mahlzeiten: Eingabe (templates/main/parts/food_entry.html) und Tabelle, genutzt auf Today und Eat.

const SIZES = {1: 'klein', 2: 'normal', 3: 'groß'};
let food_suggestions = [];

function now_time() {
    return new Date().toTimeString().slice(0, 5);
}

function load_food_suggestions() {
    return post('/api/track/food_suggestions').then(data => {
        food_suggestions = data.body.massage.suggestions;
        document.getElementById('food-suggestions').replaceChildren(
            ...food_suggestions.map(suggestion => Object.assign(document.createElement('option'), {value: suggestion.food})));
    });
}

// get_date() liefert das Datum der neuen Mahlzeit, on_added() kommt nach dem Speichern
function setup_food_entry(form, get_date, on_added) {
    const food = form.elements.food;
    const time = form.elements.time;
    const size_buttons = [...form.querySelectorAll('.segmented button')];
    const flag_button = form.querySelector('.flag-button');
    const message = form.querySelector('.form-message');
    const submit = form.querySelector('[type="submit"]');
    let size = null;
    let flag_ids = [];
    let from_suggestion = false;   // Menge und Flags kommen vom letzten Mal, nicht vom Nutzer

    const show = () => {
        size_buttons.forEach(button => button.classList.toggle('active', Number(button.value) === size));
        show_flags(flag_button, 'food', flag_ids);
    };
    const reset = () => {
        food.value = '';
        time.value = now_time();
        size = null;
        flag_ids = [];
        from_suggestion = false;
        show();
    };

    // zweiter Klick auf die gewählte Menge nimmt sie zurück
    size_buttons.forEach(button => button.onclick = () => {
        size = size === Number(button.value) ? null : Number(button.value);
        from_suggestion = false;
        show();
    });
    flag_button.onclick = (event) => open_flag_picker(event, 'food', flag_ids, ids => {
        flag_ids = ids;
        from_suggestion = false;
        show();
    });
    food.addEventListener('input', () => {
        if (!from_suggestion && (size !== null || flag_ids.length)) return;
        const known = food_suggestions.find(suggestion => suggestion.food.toLowerCase() === food.value.trim().toLowerCase());
        size = known ? known.size : null;
        flag_ids = known ? [...known.flag_ids] : [];
        from_suggestion = Boolean(known);
        show();
    });
    form.addEventListener('submit', (event) => {
        event.preventDefault();
        post('/api/track/food', {"date": get_date(), "time": time.value, "food": food.value, "size": size, "flag_ids": known_flag_ids('food', flag_ids)})
        .then(data => {
            const ok = data.body.status === 'ok';
            flash(submit, ok);
            message.textContent = ok ? '' : data.body.massage;
            if (!ok) return;
            reset();
            food.focus();
            load_food_suggestions();
            on_added();
        })
        .catch(error => {
            flash(submit, false);
            console.error('Error:', error);
        });
    });
    document.addEventListener('flags-changed', show);
    reset();
}

// Im Stift-Modus (options.editing) werden Datum, Uhrzeit, Gericht und Menge zu Eingabefeldern, gespeichert wird beim Verlassen.
// options: {editing, group_by_day, on_change}; on_change() kommt, wenn sich die Liste ändert
function show_food_table(table, list, options) {
    const columns = {...(options.editing ? {"date": "Datum"} : {}), "time": "Uhrzeit", "food": "Was", "size": "Menge", "flag_ids": "Flags"};
    table.classList.toggle('editing', options.editing);
    const rows = fill_table(table, columns, list, (cell, key, item) => food_cell(cell, key, item, options));
    rows.forEach((row, i) => {
        add_row_menu(row, food_menu(list[i], options));
        if (options.group_by_day && list[i].date !== list[i - 1]?.date) day_header(row, list, i, Object.keys(columns).length + 1);
    });
}

function food_cell(cell, key, item, options) {
    if (key === 'flag_ids') {
        cell.appendChild(flag_cell('food', item, ids => post('/api/track/food_flags', {"id": item.id, "flag_ids": ids})));
        return;
    }
    if (key === 'food') cell.className = 'wide';
    if (!options.editing) {
        cell.textContent = key === 'size' ? (SIZES[item.size] ?? '') : (item[key] ?? '');
        return;
    }

    let input;
    if (key === 'size') {
        input = document.createElement('select');
        input.append(new Option('-', ''), ...Object.entries(SIZES).map(([value, label]) => new Option(label, value)));
    } else {
        input = Object.assign(document.createElement('input'), {type: {"date": "date", "time": "time", "food": "text"}[key]});
        if (key === 'food') input.setAttribute('list', 'food-suggestions');
    }
    input.className = 'table-input';
    input.value = item[key] ?? '';
    input.onchange = () => post('/api/track/food_update', {"id": item.id, "field": key, "value": input.value})
        .then(data => {
            const ok = data.body.status === 'ok';
            flash(input, ok);
            if (!ok) {
                input.value = item[key] ?? '';
                return;
            }
            item[key] = key === 'size' ? (Number(input.value) || null) : input.value;
            if (key === 'date') options.on_change();
        })
        .catch(() => flash(input, false));
    cell.appendChild(input);
}

function food_menu(item, options) {
    const items = [
        {label: 'Nochmal essen', hint: 'heute', icon: 'copy', action: () => post('/api/track/food',
            {"date": local_date(new Date()), "time": now_time(), "food": item.food, "size": item.size, "flag_ids": known_flag_ids('food', item.flag_ids)}).then(options.on_change)},
        'separator',
        {label: 'Löschen', icon: 'trash', danger: true, action: () => post('/api/track/food_delete', {"id": item.id}).then(options.on_change)}
    ];
    if (options.group_by_day) items.unshift({label: 'Tag öffnen', icon: 'open', action: () => window.location.href = '/today?date=' + item.date});
    return items;
}

// Zeile über den Mahlzeiten eines Tages: Datum, Anzahl, letzte Uhrzeit
function day_header(first_row, list, index, colspan) {
    const meals = list.filter(item => item.date === list[index].date);
    const header = first_row.parentElement.insertRow(first_row.sectionRowIndex);
    header.className = 'group-row';
    const cell = header.insertCell();
    cell.colSpan = colspan;
    const link = Object.assign(document.createElement('a'), {href: '/today?date=' + list[index].date, textContent: format_date(list[index].date)});
    const info = Object.assign(document.createElement('span'), {className: 'muted',
        textContent: `${meals.length} ${meals.length === 1 ? 'Mahlzeit' : 'Mahlzeiten'} · zuletzt ${meals[meals.length - 1].time}`});
    cell.append(link, info);
}
