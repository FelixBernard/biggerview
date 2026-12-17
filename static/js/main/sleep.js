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
    if (value === null) return '';
    if (key === 'sleep_minutes') return `${Math.floor(value / 60)}h ${String(value % 60).padStart(2, '0')}`;
    if (key === 'date') return new Date(value + 'T12:00').toLocaleDateString('de-DE', {weekday: 'short', day: '2-digit', month: '2-digit', year: 'numeric'});
    return value;
}

window.onload = function() {
    fetch(window.origin + '/api/track/nights', {
        method: 'POST',
        headers: {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({"offset": 0})
    })
    .then(response => response.json())
    .then(data => {
        const table = document.getElementById('night-table');
        const list = data.body.massage.datas;
        const header = table.insertRow();
        for (const key in COLUMNS) header.insertCell().textContent = COLUMNS[key];
        if (list.length == 0) {
            table.insertRow().insertCell().textContent = 'Noch keine Nächte eingetragen';
        }
        list.forEach(item => {
            const row = table.insertRow();
            for (const key in COLUMNS) row.insertCell().textContent = format(key, item[key]);
        });
    })
    .catch(error => console.error('Error:', error));
}
