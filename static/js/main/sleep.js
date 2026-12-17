const COLUMNS = {
    "date": "Datum",
    "bedtime": "Ins Bett",
    "waketime": "Aufgewacht",
    "sleep_minutes": "Schlaf",
    "latency": "Einschlafen (min)",
    "wakeups": "Wach (mal)",
    "quality": "Qualität",
    "rested": "Erholt",
    "location": "Wo",
    "last_food": "Letztes Essen"
};

function format(key, value) {
    if (value === null || value === undefined) return '';
    if (key === 'sleep_minutes') return `${Math.floor(value / 60)}h ${String(value % 60).padStart(2, '0')}`;
    if (key === 'date') return format_date(value);
    return value;
}

function load() {
    post('/api/track/nights', {"offset": 0})
    .then(data => {
        const list = data.body.massage.datas;
        const rows = fill_table(document.getElementById('night-table'), COLUMNS, list, (cell, key, item) => {
            cell.textContent = format(key, item[key]);
        });
        rows.forEach((row, i) => add_row_menu(row, [
            {label: 'Tag öffnen', icon: 'open', action: () => window.location.href = '/today?date=' + list[i].date},
            'separator',
            {label: 'Nacht löschen', icon: 'trash', danger: true, action: () => post('/api/track/night_delete', {"date": list[i].date}).then(load)}
        ]));
    })
    .catch(error => console.error('Error:', error));
}

window.onload = load;
