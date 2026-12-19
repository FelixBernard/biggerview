const date_input = document.getElementById('track-date');
const night_form = document.getElementById('night-form');
const day_form = document.getElementById('day-form');
const food_edit = document.getElementById('food-edit');
let food = [];
let food_editing = false;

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

function show_food() {
    show_food_table(document.getElementById('food-table'), food, {editing: food_editing, on_change: load_food});
}

function load_food() {
    post('/api/track/get', {"date": date_input.value})
    .then(data => {
        food = data.body.massage.food;
        show_food();
    })
    .catch(error => console.error('Error:', error));
}

function load() {
    const is_today = date_input.value === local_date(new Date());
    document.getElementById('track-title').textContent = is_today ? 'Heute' : format_date(date_input.value);
    history.replaceState(null, '', is_today ? '/today' : '/today?date=' + date_input.value);
    document.getElementById('night-description').textContent = `Von ${format_date(add_days(date_input.value, -1), false)} auf ${format_date(date_input.value, false)}`;
    post('/api/track/get', {"date": date_input.value})
    .then(data => {
        const masg = data.body.massage;
        fill_form(night_form, masg.night);
        fill_form(day_form, masg.day);
        set_status('night-status', Object.keys(masg.night).length ? 'eingetragen' : 'noch leer');
        set_status('day-status', Object.keys(masg.day).length ? 'eingetragen' : 'noch leer');
        food = masg.food;
        show_food();
    })
    .catch(error => console.error('Error:', error));
    show_skill_day(document.getElementById('skill-day'), date_input.value);
}

function add_days(iso, days) {
    const date = new Date(iso + 'T12:00');
    date.setDate(date.getDate() + days);
    return local_date(date);
}

function shift_day(days) {
    date_input.value = add_days(date_input.value, days);
    load();
}

document.getElementById('save-night').addEventListener('click', (event) => save(night_form, '/api/track/night', event.currentTarget, 'night-status'));
document.getElementById('save-day').addEventListener('click', (event) => save(day_form, '/api/track/day', event.currentTarget, 'day-status'));
food_edit.innerHTML = icon('edit');
food_edit.addEventListener('click', () => {
    food_editing = !food_editing;
    food_edit.classList.toggle('active', food_editing);
    show_food();
});
document.addEventListener('flags-changed', show_food);
document.getElementById('day-before').addEventListener('click', () => shift_day(-1));
document.getElementById('day-after').addEventListener('click', () => shift_day(1));
date_input.addEventListener('change', load);

window.onload = function() {
    date_input.value = new URLSearchParams(window.location.search).get('date') ?? local_date(new Date());
    setup_food_entry(document.getElementById('food-entry'), () => date_input.value, load_food);
    Promise.all([load_flags('food'), load_food_suggestions()]).then(load);
}
