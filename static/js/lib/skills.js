// Skills: was man langsam besser kann. Pro Tag und Skill ein Eintrag mit 1 bis 3 Punkten.
// Ein Skill kann für andere mitzählen (parent_ids), deren Punkte sind dann die eigenen plus die aller Skills, die für sie zählen.

const SKILL_POINTS = {1: 'etwas', 2: 'normal', 3: 'viel'};
const STALE_DAYS = 14;  // so lange ohne Eintrag, dann wird der Skill markiert

// Ab Level n hat man 5 · n(n-1)/2 Punkte: von Level 1 auf 2 sind es 5, danach jedes Level 5 mehr.
// Mit einem normalen Eintrag am Tag ist man nach knapp 4 Wochen auf Level 5, nach gut 3½ Monaten auf Level 10
function level_start(level) {
    return 5 * level * (level - 1) / 2;
}

function skill_level(xp) {
    let level = 1;
    while (xp >= level_start(level + 1)) level++;
    return {level, start: level_start(level), next: level_start(level + 1)};
}

function skill_color(skill) {
    return COLORS[skill.color] ?? COLORS[0];
}

function skill_dot(skill) {
    const dot = Object.assign(document.createElement('span'), {className: 'skill-dot'});
    dot.style.setProperty('--skill', skill_color(skill));
    return dot;
}

function skill_badge(skill) {
    const badge = Object.assign(document.createElement('a'), {className: 'flag', href: `/skills/${skill.id}`, textContent: skill.name});
    badge.style.setProperty('--flag', skill_color(skill));
    return badge;
}

// Skills, die für skill mitzählen
function skill_children(skill, skills) {
    return skills.filter(other => other.parent_ids.includes(skill.id));
}

// wofür ein Skill mitzählt oder welche Skills für ihn zählen, beides zusammen gibt es nicht
function skill_links(skill, skills) {
    const parents = skills.filter(other => skill.parent_ids.includes(other.id));
    const children = skill_children(skill, skills);
    const links = Object.assign(document.createElement('div'), {className: 'skill-links muted'});
    if (parents.length) links.append('zählt für', ...parents.map(skill_badge));
    if (children.length) links.append('aus', ...children.map(skill_badge));
    return links;
}

function days_since(iso) {
    return Math.round((new Date(local_date(new Date()) + 'T12:00') - new Date(iso + 'T12:00')) / 86400000);
}

function last_day(skill) {
    const days = days_since(skill.last);
    return days === 0 ? 'heute' : days === 1 ? 'gestern' : `vor ${days} Tagen`;
}

function last_text(skill) {
    return skill.last ? `zuletzt ${last_day(skill)}` : 'noch kein Eintrag';
}

function is_stale(skill) {
    return !skill.archived && skill.last && days_since(skill.last) > STALE_DAYS;
}

// Einträge nach Datum, nur die der Skills in ids (ohne ids alle)
function entries_by_date(logs, ids = null) {
    const days = new Map();
    for (const log of logs) {
        if (ids && !ids.has(log.skill_id)) continue;
        if (!days.has(log.date)) days.set(log.date, []);
        days.get(log.date).push(log);
    }
    return days;
}

// Heatmap der letzten weeks Wochen bis heute, jede Spalte eine Woche von Mo bis So.
// max: Punkte an einem Tag, ab denen die Zelle die volle Farbe hat. name(skill_id) für den Tooltip, on_pick(datum) beim Klick
function heatmap(weeks, days, max, {color = 'var(--primary)', labels = false, selected = null, name, on_pick}) {
    const grid = Object.assign(document.createElement('div'), {className: 'heatmap' + (labels ? ' labeled' : '')});
    grid.style.setProperty('--heat', color);
    const shift = labels ? 1 : 0;
    if (labels) {
        ['Mo', 'Mi', 'Fr'].forEach((text, index) => {
            const label = Object.assign(document.createElement('span'), {className: 'heat-label', textContent: text});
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
        if (iso === selected) cell.classList.add('selected');
        cell.style.gridArea = `${index % 7 + 1 + shift} / ${week + 1 + shift}`;
        cell.title = [format_date(iso), ...entries.map(entry => `${name(entry.skill_id)}: ${SKILL_POINTS[entry.points]}` + (entry.note ? ` – ${entry.note}` : ''))].join('\n');
        cell.onclick = () => on_pick(iso);
        grid.appendChild(cell);
    }
    return grid;
}

// Liste der Skills für einen Tag: wählen, wie viel man daran gearbeitet hat, dazu eine Notiz.
// Ein zweiter Klick auf die gewählte Stufe löscht den Eintrag. on_change() kommt nach jedem Speichern
function show_skill_day(container, date, on_change = () => {}, empty = 'Noch keine Skills, die legst du auf der Skills-Seite an.') {
    return post('/api/skills/day', {"date": date})
    .then(data => {
        const skills = data.body.massage.skills;
        if (!skills.length) {
            container.replaceChildren(Object.assign(document.createElement('p'), {className: 'muted', textContent: empty}));
            return;
        }
        // ändert sich ein Eintrag, ändert sich auch das Level der Skills, für die er mitzählt
        const rows = new Map();
        const add_to_parents = (skill, diff) => skill.parent_ids.forEach(id => rows.get(id)?.add_xp(diff));
        skills.forEach(skill => rows.set(skill.id, skill_row(skill, date, on_change, add_to_parents)));
        container.replaceChildren(...rows.values());
    })
    .catch(error => console.error('Error:', error));
}

function skill_row(skill, date, on_change, add_to_parents) {
    const row = Object.assign(document.createElement('div'), {className: 'skill-row'});
    const name = Object.assign(document.createElement('div'), {className: 'skill-name'});
    const text = document.createElement('div');
    const level = Object.assign(document.createElement('span'), {className: 'muted'});
    text.append(Object.assign(document.createElement('a'), {href: `/skills/${skill.id}`, textContent: skill.name}), level);
    name.append(skill_dot(skill), text);

    const segmented = Object.assign(document.createElement('div'), {className: 'segmented'});
    const buttons = Object.entries(SKILL_POINTS).map(([value, label]) => Object.assign(document.createElement('button'), {type: 'button', value, textContent: label}));
    segmented.append(...buttons);
    const note = Object.assign(document.createElement('input'), {type: 'text', className: 'track-input', placeholder: 'Was hast du gemacht?', value: skill.note ?? ''});

    const show = () => {
        buttons.forEach(button => button.classList.toggle('active', Number(button.value) === skill.points));
        note.disabled = !skill.points;
        level.textContent = `Level ${skill_level(skill.xp).level}`;
    };
    row.add_xp = (diff) => {
        skill.xp += diff;
        show();
    };
    // nacheinander senden, damit bei schnellem Klicken die letzte Auswahl gewinnt
    let queue = Promise.resolve();
    const save = (element) => {
        const body = {"skill_id": skill.id, "date": date, "points": skill.points, "note": note.value};
        queue = queue.then(() => post('/api/skills/log', body))
            .then(data => {
                flash(element, data.body.status === 'ok');
                on_change();
            })
            .catch(() => flash(element, false));
    };

    buttons.forEach(button => button.onclick = () => {
        const points = Number(button.value) === skill.points ? null : Number(button.value);
        const diff = (points ?? 0) - (skill.points ?? 0);
        skill.points = points;
        if (!points) note.value = '';
        row.add_xp(diff);
        add_to_parents(skill, diff);
        save(segmented);
    });
    note.onchange = () => save(note);
    show();
    row.append(name, segmented, note);
    return row;
}

// Name, Farbe, wofür er mitzählt, Archivieren und Löschen. skills: alle Skills des Nutzers aus skills/list.
// changed() nach jeder Änderung, removed() nach dem Löschen
function open_skill_editor(event, skill, skills, {changed, removed}) {
    const popup = Object.assign(document.createElement('div'), {className: 'menu item-popup'});
    popup.appendChild(item_editor({
        item: skill,
        max_length: 60,
        back_label: 'Schließen',
        done: close_menu,
        save: (changes) => post('/api/skills/update', {id: skill.id, ...changes}),
        changed,
        extra: [{
            label: 'Zählt für …',
            icon: 'link',
            action: (click) => open_parent_picker(click, skill, skills, changed),
        }, {
            label: skill.archived ? 'Wieder aufnehmen' : 'Archivieren',
            icon: 'archive',
            action: () => post('/api/skills/update', {id: skill.id, archived: !skill.archived}).then(() => {
                close_menu();
                changed();
            }),
        }],
        remove_hint: skill.days ? `${skill.days} Tage` : '',
        remove_question: skill.days ? `„${skill.name}“ mit allen eigenen Einträgen und Notizen löschen? Archivieren behält sie.` : '',
        remove: () => post('/api/skills/delete', {id: skill.id}).then(data => {
            if (data.body.status !== 'ok') return false;
            removed();
            return true;
        }),
    }));
    open_popup(event, popup);
    popup.querySelector('input').focus({preventScroll: true});
}

// Auswahl, für welche Skills skill mitzählt. Nur eine Ebene: Skills, für die schon andere zählen, zählen selbst für keinen
function open_parent_picker(event, skill, skills, changed) {
    const picker = Object.assign(document.createElement('div'), {className: 'menu item-popup'});
    const info = (text) => Object.assign(document.createElement('div'), {className: 'menu-info', textContent: text});
    const children = skill_children(skill, skills);
    const candidates = skills.filter(other => other.id !== skill.id && !other.parent_ids.length && (!other.archived || skill.parent_ids.includes(other.id)));
    const message = info('');

    function render() {
        const rows = candidates.map(other => {
            const item = Object.assign(document.createElement('button'), {className: 'menu-item'});
            item.innerHTML = `<span class="picker-check">${skill.parent_ids.includes(other.id) ? icon('check', 14) : ''}</span>`;
            item.append(skill_dot(other), Object.assign(document.createElement('span'), {textContent: other.name}));
            item.onclick = () => toggle(other);
            return item;
        });
        picker.replaceChildren(info(`${skill.name} zählt mit für:`), ...rows, message);
    }

    function toggle(other) {
        const parent_ids = skill.parent_ids.includes(other.id) ? skill.parent_ids.filter(id => id !== other.id) : [...skill.parent_ids, other.id];
        post('/api/skills/update', {id: skill.id, parent_ids}).then(data => {
            if (data.body.status !== 'ok') {
                message.textContent = data.body.massage;
                return;
            }
            skill.parent_ids = parent_ids;
            message.textContent = '';
            render();
            changed();
        });
    }

    if (children.length) {
        picker.append(info(`Für ${skill.name} zählen schon ${children.map(child => child.name).join(', ')}. Deshalb kann es selbst für keinen anderen Skill zählen.`));
    } else if (!candidates.length) {
        picker.append(info('Leg zuerst einen Skill an, für den dieser mitzählen soll, z.B. Programmieren oder Uni.'));
    } else {
        render();
    }
    open_popup(event, picker);
    picker.querySelector('.menu-item')?.focus({preventScroll: true});
}
