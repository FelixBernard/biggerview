const date_input = document.getElementById('skill-date');
const new_skill = document.getElementById('new-skill');
const STALE_DAYS = 14;  // so lange ohne Eintrag, dann wird der Skill markiert
let skills = [];
let logs = [];

function days_since(iso) {
    return Math.round((new Date(local_date(new Date()) + 'T12:00') - new Date(iso + 'T12:00')) / 86400000);
}

function last_text(skill) {
    if (!skill.last) return 'noch kein Eintrag';
    const days = days_since(skill.last);
    return days === 0 ? 'zuletzt heute' : days === 1 ? 'zuletzt gestern' : `zuletzt vor ${days} Tagen`;
}

// Einträge nach Datum, nur die Skills, für die keep(skill_id) gilt
function entries_by_date(keep = () => true) {
    const days = new Map();
    for (const log of logs) {
        if (!keep(log.skill_id)) continue;
        if (!days.has(log.date)) days.set(log.date, []);
        days.get(log.date).push(log);
    }
    return days;
}

// Heatmap der letzten weeks Wochen bis heute, jede Spalte eine Woche von Mo bis So.
// max: Punkte an einem Tag, ab denen die Zelle die volle Farbe hat
function heatmap(weeks, days, max, {color = 'var(--primary)', labels = false} = {}) {
    const grid = Object.assign(document.createElement('div'), {className: 'heatmap' + (labels ? ' labeled' : '')});
    grid.style.setProperty('--heat', color);
    const shift = labels ? 1 : 0;
    if (labels) {
        ['Mo', 'Mi', 'Fr'].forEach((name, index) => {
            const label = Object.assign(document.createElement('span'), {className: 'heat-label', textContent: name});
            label.style.gridArea = `${2 + index * 2} / 1`;
            grid.appendChild(label);
        });
    }

    const today = local_date(new Date());
    const day = new Date(today + 'T12:00');
    day.setDate(day.getDate() - (day.getDay() + 6) % 7 - (weeks - 1) * 7);
    for (let index = 0; local_date(day) <= today; index++, day.setDate(day.getDate() + 1)) {
        const iso = local_date(day);
        const week = Math.floor(index / 7);
        // Monatsname über der ersten Woche, die in einem neuen Monat anfängt
        if (labels && index % 7 === 0 && week > 0 && day.getDate() <= 7) {
            const month = Object.assign(document.createElement('span'), {className: 'heat-label month', textContent: day.toLocaleDateString('de-DE', {month: 'short'})});
            month.style.gridArea = `1 / ${week + 2}`;
            grid.appendChild(month);
        }
        const entries = days.get(iso) ?? [];
        const points = entries.reduce((sum, entry) => sum + entry.points, 0);
        const cell = Object.assign(document.createElement('button'), {type: 'button', className: `heat-cell level-${Math.min(4, Math.ceil(points * 4 / max))}`});
        if (iso === date_input.value) cell.classList.add('selected');
        cell.style.gridArea = `${index % 7 + 1 + shift} / ${week + 1 + shift}`;
        cell.title = [format_date(iso), ...entries.map(entry => {
            const skill = skills.find(other => other.id === entry.skill_id);
            return `${skill.name}: ${SKILL_POINTS[entry.points]}` + (entry.note ? ` – ${entry.note}` : '');
        })].join('\n');
        cell.onclick = () => pick_date(iso);
        grid.appendChild(cell);
    }
    return grid;
}

function show_year() {
    const days = entries_by_date();
    const points = logs.reduce((sum, log) => sum + log.points, 0);
    document.getElementById('year-summary').textContent = days.size
        ? `${days.size} Tage mit Einträgen, zusammen ${points} Punkte`
        : 'Noch keine Einträge.';
    const scroll = document.getElementById('year-heatmap');
    scroll.replaceChildren(heatmap(53, days, 6, {labels: true}));
    scroll.scrollLeft = scroll.scrollWidth;   // auf dem Handy die letzten Wochen zeigen
}

function skill_card(skill) {
    const color = COLORS[skill.color] ?? COLORS[0];
    const card = Object.assign(document.createElement('section'), {className: 'card skill-card' + (skill.archived ? ' archived' : '')});
    card.style.setProperty('--skill', color);

    const header = Object.assign(document.createElement('div'), {className: 'skill-card-header'});
    const title = Object.assign(document.createElement('h2'), {className: 'card-title', textContent: skill.name});
    const more = Object.assign(document.createElement('button'), {className: 'picker-more', innerHTML: icon('dots', 14)});
    more.setAttribute('aria-label', 'Skill bearbeiten');
    more.onclick = (event) => open_skill_editor(event, skill);
    header.append(skill_dot(skill), title);
    if (skill.archived) header.appendChild(Object.assign(document.createElement('span'), {className: 'badge hint', textContent: 'archiviert'}));
    header.appendChild(more);

    const {level, start, next} = skill_level(skill.xp);
    const progress = Object.assign(document.createElement('div'), {className: 'skill-level'});
    progress.innerHTML = '<strong></strong><span class="muted"></span>';
    progress.children[0].textContent = `Level ${level}`;
    progress.children[1].textContent = `${skill.xp - start} von ${next - start} Punkten bis Level ${level + 1}`;
    const bar = Object.assign(document.createElement('div'), {className: 'level-bar', innerHTML: '<span></span>'});
    bar.firstChild.style.width = `${(skill.xp - start) * 100 / (next - start)}%`;

    const facts = Object.assign(document.createElement('div'), {className: 'skill-facts muted'});
    const last = Object.assign(document.createElement('span'), {textContent: last_text(skill)});
    if (!skill.archived && skill.last && days_since(skill.last) > STALE_DAYS) last.className = 'stale';
    facts.append(`${skill.days} Tage geübt · ${skill.days_30} in den letzten 30 · `, last);

    card.append(header, progress, bar, facts, heatmap(26, entries_by_date(id => id === skill.id), 3, {color}));
    return card;
}

function show_cards() {
    document.getElementById('skill-cards').replaceChildren(...skills.map(skill_card));
}

function open_skill_editor(event, skill) {
    const popup = Object.assign(document.createElement('div'), {className: 'menu item-popup'});
    popup.appendChild(item_editor({
        item: skill,
        max_length: 60,
        back_label: 'Schließen',
        done: close_menu,
        save: (changes) => post('/api/skills/update', {id: skill.id, ...changes}),
        changed: reload,
        extra: [{
            label: skill.archived ? 'Wieder aufnehmen' : 'Archivieren',
            icon: 'archive',
            action: () => post('/api/skills/update', {id: skill.id, archived: !skill.archived}).then(() => {
                close_menu();
                reload();
            }),
        }],
        remove_hint: skill.days ? `${skill.days} Tage` : '',
        remove_question: skill.days ? `„${skill.name}“ mit allen ${skill.days} Einträgen löschen? Archivieren behält sie.` : '',
        remove: () => post('/api/skills/delete', {id: skill.id}).then(data => {
            if (data.body.status !== 'ok') return false;
            reload();
            return true;
        }),
    }));
    open_popup(event, popup);
    popup.querySelector('input').focus({preventScroll: true});
}

function load_list() {
    return post('/api/skills/list')
    .then(data => {
        ({skills, logs} = data.body.massage);
        show_year();
        show_cards();
    })
    .catch(error => console.error('Error:', error));
}

function load_day() {
    const is_today = date_input.value === local_date(new Date());
    document.getElementById('day-title').textContent = is_today ? 'Heute' : format_date(date_input.value);
    document.getElementById('day-after').disabled = is_today;
    show_skill_day(document.getElementById('skill-day'), date_input.value, load_list, 'Noch keine Skills. Leg oben den ersten an.');
}

function reload() {
    load_list();
    load_day();
}

function pick_date(iso) {
    date_input.value = iso;
    load_day();
    show_year();
    show_cards();
    document.getElementById('day-card').scrollIntoView({behavior: 'smooth', block: 'nearest'});
}

function shift_day(days) {
    const date = new Date(date_input.value + 'T12:00');
    date.setDate(date.getDate() + days);
    pick_date(local_date(date));
}

new_skill.addEventListener('submit', (event) => {
    event.preventDefault();
    const message = new_skill.querySelector('.form-message');
    post('/api/skills/create', {"name": new_skill.elements.name.value})
    .then(data => {
        const ok = data.body.status === 'ok';
        flash(new_skill.elements.name, ok);
        message.textContent = ok ? '' : data.body.massage;
        if (!ok) return;
        new_skill.reset();
        reload();
    })
    .catch(error => console.error('Error:', error));
});
document.getElementById('day-before').addEventListener('click', () => shift_day(-1));
document.getElementById('day-after').addEventListener('click', () => shift_day(1));
date_input.addEventListener('change', () => {
    if (date_input.value) pick_date(date_input.value);
});

window.onload = function() {
    date_input.value = local_date(new Date());
    date_input.max = date_input.value;
    reload();
}
