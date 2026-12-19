// colors for flags and skills, the DB stores the index. The count has to match COLOR_COUNT in sql/sql.py
const COLORS = ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'];

function post(path, body = {}) {
    return fetch(window.origin + path, {
        method: 'POST',
        headers: {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        },
        body: JSON.stringify(body)
    }).then(response => response.json());
}

function local_date(date) {
    const offset = date.getTimezoneOffset() * 60000;
    return new Date(date - offset).toISOString().slice(0, 10);
}

function format_date(iso, with_year = true) {
    return new Date(iso + 'T12:00').toLocaleDateString('de-DE', {weekday: 'short', day: '2-digit', month: '2-digit', ...(with_year && {year: 'numeric'})});
}

// iso in UTC as the API sends it ("2026-12-19T17:05:00Z"), shown in local time
function format_datetime(iso) {
    return iso ? new Date(iso).toLocaleString('de-DE', {day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit'}) : '-';
}

// "Firefox auf Windows" from the user agent, enough to recognise the own devices
function describe_device(user_agent) {
    const find = list => list.find(([pattern]) => pattern.test(user_agent ?? ''))?.[1];
    const browser = find([[/Edg\//, 'Edge'], [/OPR\//, 'Opera'], [/Firefox\/|FxiOS/, 'Firefox'], [/Chrome\/|CriOS/, 'Chrome'], [/Safari\//, 'Safari']]);
    const system = find([[/iPhone/, 'iPhone'], [/iPad/, 'iPad'], [/Android/, 'Android'], [/Windows/, 'Windows'], [/Mac OS X/, 'Mac'], [/Linux/, 'Linux']]);
    return [browser, system].filter(Boolean).join(' auf ') || user_agent || 'Unbekannt';
}

// briefly outline in green or red
function flash(element, ok) {
    const name = ok ? 'saved' : 'failed';
    element.classList.add(name);
    setTimeout(() => element.classList.remove(name), 800);
}

function fill_table(table, columns, rows, render_cell) {
    table.innerHTML = '';
    const header = table.createTHead().insertRow();
    for (const key in columns) {
        header.appendChild(Object.assign(document.createElement('th'), {textContent: columns[key]}));
    }
    header.appendChild(document.createElement('th'));
    const body = table.createTBody();
    if (rows.length == 0) {
        const cell = body.insertRow().insertCell();
        cell.colSpan = Object.keys(columns).length + 1;
        cell.className = 'muted';
        cell.textContent = 'Noch keine Einträge';
    }
    return rows.map(item => {
        const row = body.insertRow();
        for (const key in columns) render_cell(row.insertCell(), key, item);
        return row;
    });
}
