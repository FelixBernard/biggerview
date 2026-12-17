const date_input = document.getElementById('track-date');
const night_form = document.getElementById('night-form');
const day_form = document.getElementById('day-form');
const food_form = document.getElementById('food-form');

const SIZES = {1: 'klein', 2: 'normal', 3: 'groß'};
const FOOD_COLUMNS = {"time": "Uhrzeit", "food": "Was", "size": "Menge", "tags": "Tags"};

function form_values(form) {
    const values = {"date": date_input.value};
    for (const input of form.elements) {
        if (!input.name) continue;
        values[input.name] = input.type === 'checkbox' ? input.checked : input.value;
    }
    return values;
}

function fill_form(form, values) {
    for (const input of form.elements) {
        if (!input.name) continue;
        const value = values[input.name];
        if (input.type === 'checkbox') {
            input.checked = Boolean(value);
        } else {
            input.value = value ?? '';
        }
    }
}

function set_status(id, text) {
    document.getElementById(id).textContent = text;
}

function save(form, path, button, status_id) {
    post(path, form_values(form))
    .then(data => {
        const ok = data.body.status === 'ok';
        flash(button, ok);
        set_status(status_id, ok ? 'Gespeichert' : data.body.massage);
    })
    .catch(error => {
        flash(button, false);
        console.error('Error:', error);
    });
}

function show_food(list) {
    const rows = fill_table(document.getElementById('food-table'), FOOD_COLUMNS, list, (cell, key, item) => {
        cell.textContent = key === 'size' ? (SIZES[item.size] ?? '') : (item[key] ?? '');
        if (key === 'food') cell.className = 'wide';
    });
    rows.forEach((row, i) => add_row_menu(row, [
        {label: 'Als neue Mahlzeit übernehmen', icon: 'copy', action: () => fill_form(food_form, list[i])},
        'separator',
        {label: 'Löschen', icon: 'trash', danger: true, action: () => post('/api/track/food_delete', {"id": list[i].id}).then(load)}
    ]));
}

function load() {
    const is_today = date_input.value === local_date(new Date());
    document.getElementById('track-title').textContent = is_today ? 'Heute' : format_date(date_input.value);
    history.replaceState(null, '', is_today ? '/today' : '/today?date=' + date_input.value);
    post('/api/track/get', {"date": date_input.value})
    .then(data => {
        const masg = data.body.massage;
        fill_form(night_form, masg.night);
        fill_form(day_form, masg.day);
        set_status('night-status', Object.keys(masg.night).length ? 'eingetragen' : 'noch leer');
        set_status('day-status', Object.keys(masg.day).length ? 'eingetragen' : 'noch leer');
        show_food(masg.food);
    })
    .catch(error => console.error('Error:', error));
}

function shift_day(days) {
    const date = new Date(date_input.value + 'T12:00');
    date.setDate(date.getDate() + days);
    date_input.value = local_date(date);
    load();
}

document.getElementById('save-night').addEventListener('click', (event) => save(night_form, '/api/track/night', event.currentTarget, 'night-status'));
document.getElementById('save-day').addEventListener('click', (event) => save(day_form, '/api/track/day', event.currentTarget, 'day-status'));
document.getElementById('add-food').addEventListener('click', (event) => {
    const button = event.currentTarget;
    post('/api/track/food', form_values(food_form))
    .then(data => {
        flash(button, data.body.status === 'ok');
        if (data.body.status === 'ok') {
            food_form.reset();
            load();
        }
    })
    .catch(error => console.error('Error:', error));
});
document.getElementById('day-before').addEventListener('click', () => shift_day(-1));
document.getElementById('day-after').addEventListener('click', () => shift_day(1));
date_input.addEventListener('change', load);

window.onload = function() {
    date_input.value = new URLSearchParams(window.location.search).get('date') ?? local_date(new Date());
    load();
}
