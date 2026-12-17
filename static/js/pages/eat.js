const entry = document.getElementById('food-entry');
const search = document.getElementById('search');
const flag_filter = document.getElementById('flag-filter');
const food_edit = document.getElementById('food-edit');
const new_flag = document.getElementById('new-flag');
let offset = 0;
let foods = [];
let stats = null;
let editing = false;
let search_timer = null;

function show() {
    show_food_table(document.getElementById('food-table'), foods, {editing, group_by_day: true, on_change: reload});
}

function load() {
    post('/api/track/foods', {"offset": offset, "flag_id": Number(flag_filter.value) || null, "search": search.value})
    .then(data => {
        foods = data.body.massage.foods;
        show();
        document.getElementById('newer').disabled = offset == 0;
        document.getElementById('older').disabled = !data.body.massage.more;
    })
    .catch(error => console.error('Error:', error));
}

function show_stats() {
    if (!stats) return;
    document.getElementById('stat-meals').textContent = stats.meals;
    document.getElementById('stat-per-day').textContent = stats.days ? (stats.meals / stats.days).toLocaleString('de-DE', {maximumFractionDigits: 1}) : '-';
    document.getElementById('stat-last').textContent = stats.avg_last ?? '-';
    const top = stats.top_flags.filter(item => find_flag('food', item.flag_id));
    document.getElementById('stat-flags').replaceChildren(...(top.length ? top.map(item => {
        const element = Object.assign(document.createElement('span'), {className: 'stat-flag'});
        element.append(flag_badge(find_flag('food', item.flag_id)), Object.assign(document.createElement('span'), {className: 'muted', textContent: `${item.count}×`}));
        return element;
    }) : [Object.assign(document.createElement('strong'), {textContent: '-'})]));
}

function load_stats() {
    post('/api/track/food_stats')
    .then(data => {
        stats = data.body.massage;
        show_stats();
    })
    .catch(error => console.error('Error:', error));
}

function filter_by(flag_id) {
    flag_filter.value = flag_id;
    offset = 0;
    show_flag_list();
    load();
}

// Filterauswahl und Flag-Karte
function show_flag_list() {
    const selected = flag_filter.value;
    flag_filter.replaceChildren(new Option('Alle Flags', ''), ...flags.food.map(flag => new Option(flag.name, flag.id)));
    flag_filter.value = find_flag('food', Number(selected)) ? selected : '';

    const list = document.getElementById('flag-list');
    if (!flags.food.length) {
        list.replaceChildren(Object.assign(document.createElement('p'), {className: 'muted', textContent: 'Noch keine Flags.'}));
        return;
    }
    list.replaceChildren(...flags.food.map(flag => {
        const row = Object.assign(document.createElement('div'), {className: 'flag-row' + (String(flag.id) === flag_filter.value ? ' selected' : '')});
        const pick = Object.assign(document.createElement('button'), {className: 'flag-row-name'});
        pick.append(flag_badge(flag));
        pick.onclick = () => filter_by(String(flag.id) === flag_filter.value ? '' : flag.id);
        const count = Object.assign(document.createElement('span'), {className: 'muted', textContent: `${flag.count}×`});
        const more = Object.assign(document.createElement('button'), {className: 'picker-more', innerHTML: icon('dots', 14)});
        more.setAttribute('aria-label', 'Flag bearbeiten');
        more.onclick = (event) => open_flag_editor(event, 'food', flag);
        row.append(pick, count, more);
        return row;
    }));
}

// nach Hinzufügen, Löschen oder Verschieben: Verlauf, Zahlen und Zähler der Flags neu laden
function reload() {
    load();
    load_stats();
    load_flags('food').then(show_flag_list);
}

food_edit.innerHTML = icon('edit');
food_edit.addEventListener('click', () => {
    editing = !editing;
    food_edit.classList.toggle('active', editing);
    show();
});
search.addEventListener('input', () => {
    clearTimeout(search_timer);
    search_timer = setTimeout(() => { offset = 0; load(); }, 250);
});
flag_filter.addEventListener('change', () => filter_by(flag_filter.value));
new_flag.addEventListener('keydown', (event) => {
    if (event.key !== 'Enter' || !new_flag.value.trim()) return;
    post('/api/flags/create', {"scope": "food", "name": new_flag.value.trim()})
    .then(data => {
        const ok = data.body.status === 'ok';
        flash(new_flag, ok);
        if (!ok) return;
        new_flag.value = '';
        load_flags('food').then(show_flag_list);
    });
});
document.getElementById('newer').addEventListener('click', () => { offset -= 1; load(); });
document.getElementById('older').addEventListener('click', () => { offset += 1; load(); });
document.addEventListener('flags-changed', () => {
    const filter = flag_filter.value;
    show();
    show_stats();
    show_flag_list();
    if (flag_filter.value !== filter) filter_by('');   // Filter-Flag wurde gelöscht
});

window.onload = function() {
    entry.elements.date.value = local_date(new Date());
    setup_food_entry(entry, () => entry.elements.date.value, reload);
    Promise.all([load_flags('food'), load_food_suggestions()]).then(() => {
        show_flag_list();
        load();
        load_stats();
    });
}
