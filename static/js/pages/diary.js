const COLUMNS = {
    "date": "Datum",
    "diarytext": "Eintrag",
    "flag_ids": "Flags"
};
let offset = 0;
let list = [];

function save_text(input, date) {
    post('/api/update_diary', {"date": date, "field": "diarytext", "value": input.value})
    .then(data => flash(input, data.body.status === 'ok'))
    .catch(error => {
        flash(input, false);
        console.error('Fehler beim Speichern:', error);
    });
}

function save_flags(date, ids) {
    return post('/api/diary/flags', {"date": date, "flag_ids": ids});
}

function show() {
    const rows = fill_table(document.getElementById('diary-table'), COLUMNS, list, (cell, key, item) => {
        if (key === 'date') {
            cell.textContent = format_date(item.date);
        } else if (key === 'flag_ids') {
            cell.appendChild(flag_cell('day', item, ids => save_flags(item.date, ids)));
        } else {
            const input = Object.assign(document.createElement('input'), {type: 'text', value: item.diarytext ?? '', className: 'table-input'});
            input.onchange = () => save_text(input, item.date);
            cell.className = 'wide';
            cell.appendChild(input);
        }
    });
    rows.forEach((row, i) => add_row_menu(row, [
        {label: 'Tag öffnen', icon: 'open', action: () => window.location.href = '/today?date=' + list[i].date},
        {label: 'Flags bearbeiten', icon: 'edit', action: () => row.querySelector('.flag-button').click()},
        'separator',
        {label: 'Löschen', icon: 'trash', danger: true, action: () => post('/api/delete_diary', {"date": list[i].date}).then(load)}
    ]));
}

function load() {
    post('/api/diary', {"offset": offset})
    .then(data => {
        list = data.body.massage.datas;
        show();
        document.getElementById('newer').disabled = offset == 0;
        document.getElementById('older').disabled = list.length < 50;
    })
    .catch(error => console.error('Error:', error));
}

document.getElementById('today').addEventListener('click', () => post('/api/today').then(load));
document.getElementById('add-all').addEventListener('click', () => post('/api/add_all').then(load));
document.getElementById('newer').addEventListener('click', () => { offset -= 1; load(); });
document.getElementById('older').addEventListener('click', () => { offset += 1; load(); });
document.addEventListener('flags-changed', show);

window.onload = () => load_flags('day').then(load);
