const outcome_select = document.getElementById('outcome');
const TIME_KEYS = new Set(['bedtime', 'last_food', 'last_caffeine', 'sport_end']);
const STRONG_Q = 0.05;
const HINT_P = 0.05;
const FEW_N = 10;

let result = null;
let labels = {};
let selected_feature = null;
let scatter_chart = null;

const css = getComputedStyle(document.documentElement);
const color = (name) => css.getPropertyValue(name).trim();

function format_hours(value) {
    const minutes = Math.round((value % 24) * 60);
    return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
}

function format_value(key, value) {
    if (value === null || value === undefined) return '';
    if (TIME_KEYS.has(key)) return format_hours(value);
    if (key === 'sleep_minutes') return `${Math.floor(value / 60)}h ${String(Math.round(value % 60)).padStart(2, '0')}`;
    return Number.isInteger(value) ? value : value.toFixed(1);
}

function format_r(r) {
    return (Math.abs(r) < 0.005 ? 0 : r).toFixed(2);
}

function average(values) {
    const list = values.filter(v => v !== null && v !== undefined);
    return list.length ? list.reduce((a, b) => a + b, 0) / list.length : null;
}

// r -> Hintergrund zwischen grauer Mitte und blau/rot
function cell_color(r) {
    const pole = r >= 0 ? color('--positive') : color('--negative');
    return `color-mix(in srgb, ${pole} ${Math.round(Math.abs(r) * 85)}%, ${color('--neutral')})`;
}

function badge(item) {
    if (item.q < STRONG_Q) return '<span class="badge strong">deutlich</span>';
    if (item.p < HINT_P) return '<span class="badge hint">Hinweis</span>';
    return '';
}

function show_stats() {
    const nights = result.nights;
    document.getElementById('stat-nights').textContent = nights.length;
    const sleep = average(nights.map(n => n.sleep_minutes));
    const quality = average(nights.map(n => n.quality));
    const bedtime = average(nights.map(n => n.bedtime));
    document.getElementById('stat-sleep').textContent = sleep === null ? '-' : format_value('sleep_minutes', sleep);
    document.getElementById('stat-quality').textContent = quality === null ? '-' : quality.toFixed(1);
    document.getElementById('stat-bedtime').textContent = bedtime === null ? '-' : format_hours(bedtime);
}

function menu_items(item) {
    return [
        {info: `${item.n} Nächte, p = ${item.p.toFixed(3)}, q = ${item.q.toFixed(3)}`},
        {label: 'Streudiagramm anzeigen', icon: 'chart', action: () => {
            outcome_select.value = item.outcome;
            show_scatter(item.feature);
        }},
        {label: 'Werte kopieren (CSV)', icon: 'copy', action: () => copy_values(item.feature, item.outcome)}
    ];
}

function copy_values(feature, outcome) {
    const lines = [`date,${feature},${outcome}`];
    result.nights.forEach(n => lines.push(`${n.date},${n[feature] ?? ''},${n[outcome] ?? ''}`));
    navigator.clipboard.writeText(lines.join('\n'));
}

function show_ranking() {
    const outcome = outcome_select.value;
    document.getElementById('ranking-title').textContent = `Was hängt mit ${labels[outcome]} zusammen`;
    const list = result.correlations.filter(c => c.outcome === outcome).sort((a, b) => Math.abs(b.r) - Math.abs(a.r));
    const container = document.getElementById('ranking');
    container.innerHTML = '';
    if (list.length == 0) {
        container.innerHTML = '<p class="muted">Noch zu wenig Daten. Ab 3 Nächten mit Werten wird gerechnet, aussagekräftig wird es ab etwa 2-3 Wochen.</p>';
        return;
    }
    list.forEach(item => {
        const row = document.createElement('button');
        row.className = 'ranking-row' + (item.n < FEW_N ? ' few' : '') + (item.feature === selected_feature ? ' selected' : '');
        row.title = `r = ${format_r(item.r)}, n = ${item.n}, p = ${item.p.toFixed(3)}`;
        row.innerHTML = `<span></span>
            <span class="bar-track"><span class="bar ${item.r >= 0 ? 'positive' : 'negative'}" style="width: ${Math.abs(item.r) * 50}%"></span></span>
            <span class="ranking-value">${format_r(item.r)}</span>
            <span>${badge(item)}</span>`;
        row.firstChild.textContent = labels[item.feature];
        row.onclick = (event) => open_menu(event, menu_items(item));
        container.appendChild(row);
    });
}

function show_matrix() {
    const table = document.getElementById('matrix');
    table.innerHTML = '';
    const header = table.createTHead().insertRow();
    header.appendChild(document.createElement('th'));
    result.outcomes.forEach(([key, label]) => header.appendChild(Object.assign(document.createElement('th'), {textContent: label})));
    const body = table.createTBody();
    result.features.forEach(([feature, label]) => {
        if (!result.correlations.some(c => c.feature === feature)) return;
        const row = body.insertRow();
        row.insertCell().textContent = label;
        result.outcomes.forEach(([outcome]) => {
            const cell = row.insertCell();
            const item = result.correlations.find(c => c.feature === feature && c.outcome === outcome);
            if (!item) return;
            cell.className = 'cell' + (item.n < FEW_N ? ' few' : '');
            cell.style.backgroundColor = cell_color(item.r);
            cell.textContent = format_r(item.r);
            cell.title = `${label} / ${labels[outcome]}: r = ${format_r(item.r)}, n = ${item.n}, p = ${item.p.toFixed(3)}`;
            cell.onclick = (event) => open_menu(event, menu_items(item));
        });
    });
}

function axis(key) {
    return {
        title: {display: true, text: labels[key]},
        grid: {color: color('--border')},
        ticks: {callback: (value) => format_value(key, value)}
    };
}

function show_scatter(feature) {
    selected_feature = feature;
    const outcome = outcome_select.value;
    const item = result.correlations.find(c => c.feature === feature && c.outcome === outcome);
    const points = result.nights
        .filter(n => n[feature] !== null && n[feature] !== undefined && n[outcome] !== null && n[outcome] !== undefined)
        .map(n => ({x: n[feature], y: n[outcome], date: n.date}));
    document.getElementById('scatter-title').textContent = `${labels[feature]} / ${labels[outcome]}`;
    document.getElementById('scatter-description').textContent = item ? `r = ${format_r(item.r)} aus ${item.n} Nächten` : 'Zu wenig Werte';
    if (scatter_chart) scatter_chart.destroy();
    scatter_chart = new Chart(document.getElementById('scatter-chart'), {
        type: 'scatter',
        data: {datasets: [{data: points, backgroundColor: color('--positive') + 'aa', borderColor: color('--surface-solid'), borderWidth: 2, pointRadius: 5, pointHoverRadius: 7}]},
        options: {
            maintainAspectRatio: false,
            plugins: {
                legend: {display: false},
                tooltip: {callbacks: {
                    title: (items) => format_date(items[0].raw.date),
                    label: (context) => `${labels[feature]}: ${format_value(feature, context.raw.x)}, ${labels[outcome]}: ${format_value(outcome, context.raw.y)}`
                }}
            },
            scales: {x: axis(feature), y: axis(outcome)}
        }
    });
    show_ranking();
}

// Verlauf als Fläche wie in Beszel, Fadenkreuz-Tooltip über den Index
function time_chart(canvas_id, rows, key) {
    const points = rows.filter(r => r[key] !== null && r[key] !== undefined);
    const canvas = document.getElementById(canvas_id);
    const gradient = canvas.getContext('2d').createLinearGradient(0, 0, 0, canvas.parentElement.clientHeight);
    gradient.addColorStop(0, color('--positive') + '55');
    gradient.addColorStop(1, color('--positive') + '00');
    new Chart(canvas, {
        type: 'line',
        data: {
            labels: points.map(p => format_date(p.date)),
            datasets: [{data: points.map(p => p[key]), borderColor: color('--positive'), backgroundColor: gradient, fill: key !== 'bedtime' && key !== 'weight', borderWidth: 2, pointRadius: 0, pointHoverRadius: 4, tension: 0.3}]
        },
        options: {
            maintainAspectRatio: false,
            interaction: {mode: 'index', intersect: false},
            plugins: {
                legend: {display: false},
                tooltip: {callbacks: {label: (context) => format_value(key, context.raw)}}
            },
            scales: {
                x: {grid: {display: false}, ticks: {maxTicksLimit: 6, maxRotation: 0}},
                y: {grid: {color: color('--border')}, ticks: {callback: (value) => format_value(key, value)}}
            }
        }
    });
}

window.onload = function() {
    Chart.defaults.color = color('--muted');
    Chart.defaults.borderColor = color('--border');
    Chart.defaults.font.family = color('--font-family');

    post('/api/track/analysis')
    .then(data => {
        result = data.body.massage;
        labels = Object.fromEntries([...result.outcomes, ...result.features]);
        result.outcomes.forEach(([key, label]) => outcome_select.appendChild(new Option(label, key)));
        outcome_select.onchange = () => selected_feature ? show_scatter(selected_feature) : show_ranking();

        show_stats();
        show_ranking();
        show_matrix();
        time_chart('sleep-chart', result.nights, 'sleep_minutes');
        time_chart('quality-chart', result.nights, 'quality');
        time_chart('bedtime-chart', result.nights, 'bedtime');
        time_chart('weight-chart', result.days, 'weight');

        const strongest = result.correlations.filter(c => c.outcome === outcome_select.value).sort((a, b) => Math.abs(b.r) - Math.abs(a.r))[0];
        if (strongest) show_scatter(strongest.feature);
    })
    .catch(error => console.error('Error:', error));
}
