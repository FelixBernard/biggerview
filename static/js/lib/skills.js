// Skills: was man langsam besser kann. Pro Tag und Skill ein Eintrag mit 1 bis 3 Punkten.

const SKILL_POINTS = {1: 'etwas', 2: 'normal', 3: 'viel'};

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

function skill_dot(skill) {
    const dot = Object.assign(document.createElement('span'), {className: 'skill-dot'});
    dot.style.setProperty('--skill', COLORS[skill.color] ?? COLORS[0]);
    return dot;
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
        container.replaceChildren(...skills.map(skill => skill_row(skill, date, on_change)));
    })
    .catch(error => console.error('Error:', error));
}

function skill_row(skill, date, on_change) {
    const row = Object.assign(document.createElement('div'), {className: 'skill-row'});
    const name = Object.assign(document.createElement('div'), {className: 'skill-name'});
    const text = document.createElement('div');
    const level = Object.assign(document.createElement('span'), {className: 'muted'});
    text.append(Object.assign(document.createElement('span'), {textContent: skill.name}), level);
    name.append(skill_dot(skill), text);

    const segmented = Object.assign(document.createElement('div'), {className: 'segmented'});
    const buttons = Object.entries(SKILL_POINTS).map(([value, text]) => Object.assign(document.createElement('button'), {type: 'button', value, textContent: text}));
    segmented.append(...buttons);
    const note = Object.assign(document.createElement('input'), {type: 'text', className: 'track-input', placeholder: 'Was hast du gemacht?', value: skill.note ?? ''});

    const show = () => {
        buttons.forEach(button => button.classList.toggle('active', Number(button.value) === skill.points));
        note.disabled = !skill.points;
        level.textContent = `Level ${skill_level(skill.xp).level}`;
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
        skill.xp += (points ?? 0) - (skill.points ?? 0);
        skill.points = points;
        if (!points) note.value = '';
        show();
        save(segmented);
    });
    note.onchange = () => save(note);
    show();
    row.append(name, segmented, note);
    return row;
}
