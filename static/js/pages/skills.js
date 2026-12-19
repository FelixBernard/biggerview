const date_input = document.getElementById('skill-date');
const new_skill = document.getElementById('new-skill');
let skills = [];
let logs = [];

function skill_name(id) {
    return skills.find(skill => skill.id === id)?.name ?? '';
}

function show_year() {
    const days = entries_by_date(logs);
    const points = logs.reduce((sum, log) => sum + log.points, 0);
    document.getElementById('year-summary').textContent = days.size
        ? `${days.size} Tage mit Einträgen, zusammen ${points} Punkte`
        : 'Noch keine Einträge.';
    const scroll = document.getElementById('year-heatmap');
    scroll.replaceChildren(heatmap(53, days, 6, {labels: true, selected: date_input.value, name: skill_name, on_pick: pick_date}));
    scroll.scrollLeft = scroll.scrollWidth;   // auf dem Handy die letzten Wochen zeigen
}

function skill_card(skill) {
    const children = skill_children(skill, skills);
    const card = Object.assign(document.createElement('section'), {className: 'card skill-card' + (skill.archived ? ' archived' : '')});
    card.style.setProperty('--skill', skill_color(skill));

    const header = Object.assign(document.createElement('div'), {className: 'skill-card-header'});
    const title = Object.assign(document.createElement('h2'), {className: 'card-title'});
    title.appendChild(Object.assign(document.createElement('a'), {href: `/skills/${skill.id}`, textContent: skill.name}));
    const more = Object.assign(document.createElement('button'), {className: 'picker-more', innerHTML: icon('dots', 14)});
    more.setAttribute('aria-label', 'Skill bearbeiten');
    more.onclick = (event) => open_skill_editor(event, skill, skills, {changed: reload, removed: reload});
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
    const last = Object.assign(document.createElement('span'), {textContent: last_text(skill), className: is_stale(skill) ? 'stale' : ''});
    facts.append(`${skill.days} Tage geübt · ${skill.days_30} in den letzten 30 · `, last);

    // Skills, für die andere mitzählen, sammeln mehr Punkte pro Tag, deshalb erst ab 6 die volle Farbe
    const days = entries_by_date(logs, new Set([skill.id, ...children.map(child => child.id)]));
    const map = heatmap(26, days, children.length ? 6 : 3, {color: skill_color(skill), selected: date_input.value, name: skill_name, on_pick: pick_date});
    card.append(header, progress, bar, facts, skill_links(skill, skills), map);
    return card;
}

// Skills, für die andere mitzählen, zuerst, archivierte zuletzt, sonst nach Name wie von der API
function show_cards() {
    const has_children = (skill) => skills.some(other => other.parent_ids.includes(skill.id));
    const order = [...skills].sort((a, b) => a.archived - b.archived || has_children(b) - has_children(a));
    document.getElementById('skill-cards').replaceChildren(...order.map(skill_card));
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
    date_input.max = local_date(new Date());
    date_input.value = new URLSearchParams(window.location.search).get('date') ?? date_input.max;
    reload();
}
