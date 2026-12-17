const date_input = document.getElementById('track-date');
const night_form = document.getElementById('night-form');
const day_form = document.getElementById('day-form');
const food_form = document.getElementById('food-form');

const SIZES = {1: 'klein', 2: 'normal', 3: 'groß'};

function local_date(date) {
    const offset = date.getTimezoneOffset() * 60000;
    return new Date(date - offset).toISOString().slice(0, 10);
}

function post(path, body) {
    return fetch(window.origin + path, {
        method: 'POST',
        headers: {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
    }).then(response => response.json());
}

function flash(element, ok) {
    element.style.transition = "0.5s";
    element.style.boxShadow = ok ? "0 0 10px #1fff1f8d" : "0 0 10px #ff1f1f8d";
    setTimeout(() => element.style.boxShadow = "none", 500);
}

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

function save(form, path, button) {
    post(path, form_values(form))
    .then(data => {
        flash(button, data.body.status === 'ok');
        if (data.body.status !== 'ok') console.error('Fehler beim Speichern:', data.body.massage);
    })
    .catch(error => {
        flash(button, false);
        console.error('Error:', error);
    });
}

function show_food(list) {
    const table = document.getElementById('food-table');
    table.innerHTML = '';
    list.forEach(item => {
        const row = table.insertRow();
        row.insertCell().textContent = item.time;
        row.insertCell().textContent = item.food;
        row.insertCell().textContent = SIZES[item.size] ?? '';
        row.insertCell().textContent = item.tags ?? '';
        const button = document.createElement('button');
        button.className = 'button';
        button.textContent = 'Löschen';
        button.onclick = () => post('/api/track/food_delete', {"id": item.id}).then(load);
        row.insertCell().appendChild(button);
    });
}

function load() {
    post('/api/track/get', {"date": date_input.value})
    .then(data => {
        const masg = data.body.massage;
        fill_form(night_form, masg.night);
        fill_form(day_form, masg.day);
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

document.getElementById('save-night').addEventListener('click', (event) => save(night_form, '/api/track/night', event.target));
document.getElementById('save-day').addEventListener('click', (event) => save(day_form, '/api/track/day', event.target));
document.getElementById('add-food').addEventListener('click', (event) => {
    post('/api/track/food', form_values(food_form))
    .then(data => {
        flash(event.target, data.body.status === 'ok');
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
    date_input.value = local_date(new Date());
    load();
}
