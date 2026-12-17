const COLUMNS = {
    "date": "Datum",
    "diarytext": "Eintrag",
    "flags": "Flags"
};
let offset = 0;

function save_field(input, date, field) {
    post('/api/update_diary', {"date": date, "field": field, "value": input.value})
    .then(data => flash(input, data.body.status === 'ok'))
    .catch(error => {
        flash(input, false);
        console.error('Fehler beim Speichern:', error);
    });
}

function load() {
    post('/api/diary', {"offset": offset})
    .then(data => {
        const list = data.body.massage.datas;
        const rows = fill_table(document.getElementById('diary-table'), COLUMNS, list, (cell, key, item) => {
            if (key === 'date') {
                cell.textContent = format_date(item.date);
                return;
            }
            const input = Object.assign(document.createElement('input'), {type: 'text', value: item[key] ?? '', className: 'table-input'});
            input.onchange = () => save_field(input, item.date, key);
            if (key === 'diarytext') cell.className = 'wide';
            cell.appendChild(input);
        });
        rows.forEach((row, i) => add_row_menu(row, [
            {label: 'Tag öffnen', icon: 'open', action: () => window.location.href = '/today?date=' + list[i].date},
            'separator',
            {label: 'Löschen', icon: 'trash', danger: true, action: () => post('/api/delete_diary', {"date": list[i].date}).then(load)}
        ]));
        document.getElementById('newer').disabled = offset == 0;
        document.getElementById('older').disabled = list.length < 50;
    })
    .catch(error => console.error('Error:', error));
}

document.getElementById('today').addEventListener('click', () => post('/api/today').then(load));
document.getElementById('add-all').addEventListener('click', () => post('/api/add_all').then(load));
document.getElementById('newer').addEventListener('click', () => { offset -= 1; load(); });
document.getElementById('older').addEventListener('click', () => { offset += 1; load(); });

window.onload = load;
