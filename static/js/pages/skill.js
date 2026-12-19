// One skill: level, heatmap over a year, notes and all entries, including those of the skills that count for it
const skill_id = Number(window.location.pathname.split('/').pop());
const note_form = document.getElementById('note-form');
let skills = [];
let skill = null;
let logs = [];
let notes = [];

function skill_name(id) {
    return skills.find(other => other.id === id)?.name ?? '';
}

function open_day(iso) {
    window.location.href = '/skills?date=' + iso;
}

function show_skill() {
    const name = document.getElementById('skill-name');
    name.replaceChildren(skill_dot(skill), skill.name);
    if (skill.archived) name.appendChild(Object.assign(document.createElement('span'), {className: 'badge hint', textContent: 'archiviert'}));
    document.getElementById('skill-links').replaceChildren(skill_links(skill, skills));

    const {level, start, next} = skill_level(skill.xp);
    document.getElementById('stat-level').textContent = level;
    document.getElementById('stat-bar').style.width = `${(skill.xp - start) * 100 / (next - start)}%`;
    document.getElementById('stat-next').textContent = `${skill.xp - start} von ${next - start} Punkten bis Level ${level + 1}`;
    document.getElementById('stat-xp').textContent = skill.xp;
    document.getElementById('stat-days').textContent = skill.days;
    document.getElementById('stat-days-30').textContent = `${skill.days_30} in den letzten 30 Tagen`;
    const last = document.getElementById('stat-last');
    last.textContent = skill.last ? last_day(skill) : '-';
    last.classList.toggle('stale', Boolean(is_stale(skill)));
    document.body.style.setProperty('--skill', skill_color(skill));
}

function show_logs() {
    const children = skill_children(skill, skills);
    const scroll = document.getElementById('skill-heatmap');
    scroll.replaceChildren(heatmap(53, entries_by_date(logs), children.length ? 6 : 3, {labels: true, color: skill_color(skill), name: skill_name, on_pick: open_day}));
    scroll.scrollLeft = scroll.scrollWidth;

    document.getElementById('history-description').textContent = children.length
        ? `Eigene Einträge und die von ${children.map(child => child.name).join(', ')}.`
        : 'Alle Einträge, die neuesten zuerst.';
    const columns = children.length ? {date: 'Datum', skill: 'Skill', points: 'Wie viel', note: 'Was'} : {date: 'Datum', points: 'Wie viel', note: 'Was'};
    const rows = fill_table(document.getElementById('history'), columns, logs, (cell, key, log) => {
        if (key === 'date') cell.textContent = format_date(log.date);
        if (key === 'skill') cell.appendChild(skill_badge(skills.find(other => other.id === log.skill_id)));
        if (key === 'points') cell.textContent = SKILL_POINTS[log.points];
        if (key === 'note') cell.textContent = log.note ?? '';
    });
    rows.forEach((row, i) => add_row_menu(row, [{label: 'Tag bearbeiten', icon: 'edit', action: () => open_day(logs[i].date)}]));
}

// the text field grows with the text
function fit(area) {
    area.style.height = 'auto';
    area.style.height = `${area.scrollHeight + 2}px`;
}

function note_item(note) {
    const item = Object.assign(document.createElement('div'), {className: 'note'});
    const header = Object.assign(document.createElement('div'), {className: 'note-header'});
    const more = Object.assign(document.createElement('button'), {className: 'picker-more', innerHTML: icon('dots', 14)});
    more.setAttribute('aria-label', 'Notiz-Menü');
    more.onclick = (event) => open_menu(event, [{label: 'Löschen', icon: 'trash', danger: true, action: () => {
        post('/api/skills/note_delete', {id: note.id}).then(data => data.body.status === 'ok' ? load() : flash(item, false));
    }}]);
    header.append(Object.assign(document.createElement('span'), {className: 'muted', textContent: format_date(note.date)}), more);

    const text = Object.assign(document.createElement('textarea'), {className: 'note-text', value: note.text, maxLength: 5000, rows: 1});
    text.oninput = () => fit(text);
    text.onchange = () => post('/api/skills/note_update', {id: note.id, text: text.value})
        .then(data => flash(text, data.body.status === 'ok'))
        .catch(() => flash(text, false));
    item.append(header, text);
    return item;
}

function show_notes() {
    const list = document.getElementById('notes');
    if (!notes.length) {
        list.replaceChildren(Object.assign(document.createElement('p'), {className: 'muted', textContent: 'Noch keine Notizen.'}));
        return;
    }
    list.replaceChildren(...notes.map(note_item));
    list.querySelectorAll('textarea').forEach(fit);
}

function show_missing() {
    document.querySelector('.page').innerHTML = '<div class="page-header"><div><a class="back-link" href="/skills">&lsaquo; Skills</a><h1>Diesen Skill gibt es nicht</h1><p>Vielleicht wurde er gelöscht.</p></div></div>';
}

function load() {
    Promise.all([post('/api/skills/list'), post('/api/skills/detail', {id: skill_id})])
    .then(([list, detail]) => {
        skills = list.body.massage.skills;
        skill = skills.find(other => other.id === skill_id);
        if (!skill || detail.body.status !== 'ok') return show_missing();
        ({logs, notes} = detail.body.massage);
        show_skill();
        show_logs();
        show_notes();
    })
    .catch(error => console.error('Error:', error));
}

note_form.addEventListener('submit', (event) => {
    event.preventDefault();
    const text = note_form.elements.text;
    post('/api/skills/note_add', {skill_id, date: local_date(new Date()), text: text.value})
    .then(data => {
        const ok = data.body.status === 'ok';
        flash(text, ok);
        note_form.querySelector('.form-message').textContent = ok ? '' : data.body.massage;
        if (!ok) return;
        note_form.reset();
        load();
    })
    .catch(error => console.error('Error:', error));
});
note_form.elements.text.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) note_form.requestSubmit();
});
const menu_button = document.getElementById('skill-menu');
menu_button.innerHTML = icon('dots');
menu_button.addEventListener('click', (event) => {
    if (skill) open_skill_editor(event, skill, skills, {changed: load, removed: () => window.location.replace('/skills')});
});

window.onload = load;
