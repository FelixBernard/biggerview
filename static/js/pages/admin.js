// Admin: accounts of everyone, all sessions, login events
const account_form = document.getElementById('account-form');
const account_message = document.getElementById('account-message');
const notice = document.getElementById('password-notice');
const only_failed = document.getElementById('only-failed');
const EVENTS = {
    login: 'Login', failed: 'Fehlversuch', totp_failed: 'Falscher Code', totp_setup: 'App eingerichtet', logout: 'Logout',
    password: 'Passwort geändert', created: 'Konto angelegt', role: 'Rolle geändert', password_reset: 'Passwort zurückgesetzt',
    totp_reset: 'App zurückgesetzt', logout_all: 'Überall abgemeldet', deleted: 'Konto gelöscht',
};
let offset = 0;

function format_size(bytes) {
    return bytes < 1024 * 1024 ? `${Math.round(bytes / 1024)} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

// runs an account action, shows a new password or the error and reloads
function account_action(path, account, extra = {}) {
    return post(path, {id: account.id, ...extra}).then(data => {
        const ok = data.body.status === 'ok';
        account_message.textContent = ok ? '' : data.body.massage;
        notice.hidden = true;
        if (ok && data.body.massage.password) show_password(account.email, data.body.massage.password);
        load();
        return ok;
    });
}

function show_password(email, password) {
    notice.querySelector('span').textContent = email;
    notice.querySelector('code').textContent = password;
    notice.hidden = false;
}

function account_menu(account) {
    if (account.self) return [{info: 'Dein eigenes Konto änderst du unter Profil'}];
    const make = account.role === 'admin' ? {role: 'member', label: 'Zum Member machen'} : {role: 'admin', label: 'Zum Admin machen'};
    const items = [
        {label: make.label, action: () => account_action('/api/admin/account_role', account, {role: make.role})},
        {label: 'Neues Passwort', icon: 'edit', action: () => account_action('/api/admin/account_password', account)},
    ];
    if (account.role === 'admin' && account.totp) items.push({label: 'Authenticator zurücksetzen', action: () => account_action('/api/admin/account_totp', account)});
    items.push(
        {label: 'Überall abmelden', icon: 'logout', action: () => account_action('/api/admin/account_logout', account)},
        'separator',
        {label: 'Löschen', icon: 'trash', danger: true, hint: 'mit allen Einträgen', action: () => {
            if (confirm(`${account.email} und alle Einträge des Kontos löschen?`)) account_action('/api/admin/account_delete', account);
        }},
    );
    return items;
}

function show_accounts(accounts) {
    const columns = {email: 'E-Mail', role: 'Rolle', entries: 'Einträge', last_entry: 'Letzter Eintrag', last_login: 'Letzter Login', created: 'Angelegt'};
    const rows = fill_table(document.getElementById('accounts'), columns, accounts, (cell, key, account) => {
        if (key === 'email') {
            cell.textContent = account.email;
            if (account.self) cell.appendChild(Object.assign(document.createElement('span'), {className: 'badge hint', textContent: 'du'}));
        }
        if (key === 'role') cell.textContent = account.role === 'admin' ? (account.totp ? 'Admin' : 'Admin, App noch nicht eingerichtet') : 'Member';
        if (key === 'entries') cell.textContent = account.entries;
        if (key === 'last_entry') cell.textContent = account.last_entry ? format_date(account.last_entry) : '-';
        if (key === 'last_login' || key === 'created') cell.textContent = format_datetime(account[key]);
    });
    rows.forEach((row, i) => add_row_menu(row, account_menu(accounts[i])));
}

function show_sessions(sessions) {
    const columns = {email: 'Konto', device: 'Gerät', last_seen: 'Zuletzt aktiv', created: 'Angemeldet seit', ip: 'IP'};
    const rows = fill_table(document.getElementById('sessions'), columns, sessions, (cell, key, session) => {
        if (key === 'email') cell.textContent = session.email;
        if (key === 'device') {
            cell.textContent = describe_device(session.user_agent);
            cell.title = session.user_agent ?? '';
            if (session.current) cell.appendChild(Object.assign(document.createElement('span'), {className: 'badge hint', textContent: 'dieses Gerät'}));
        }
        if (key === 'last_seen' || key === 'created') cell.textContent = format_datetime(session[key]);
        if (key === 'ip') cell.textContent = session.ip ?? '';
    });
    rows.forEach((row, i) => {
        if (sessions[i].current) return add_row_menu(row, [{info: 'Abmelden geht unter Profil'}]);
        add_row_menu(row, [{label: 'Abmelden', icon: 'logout', danger: true, action: () => post('/api/admin/session_delete', {id: sessions[i].id}).then(load)}]);
    });
}

function load() {
    post('/api/admin/overview').then(data => {
        const overview = data.body.massage;
        document.getElementById('stat-accounts').textContent = overview.accounts.length;
        document.getElementById('stat-sessions').textContent = overview.sessions.length;
        document.getElementById('stat-failed').textContent = overview.failed_24h;
        document.getElementById('stat-db').textContent = format_size(overview.database.size);
        document.getElementById('stat-db-version').textContent = overview.database.version;
        show_accounts(overview.accounts);
        show_sessions(overview.sessions);
    });
    load_events();
}

function load_events() {
    post('/api/admin/events', {offset, failed: only_failed.checked}).then(data => {
        const events = data.body.massage.events;
        const columns = {time: 'Zeit', event: 'Was', email: 'E-Mail', device: 'Gerät', ip: 'IP'};
        fill_table(document.getElementById('events'), columns, events, (cell, key, event) => {
            if (key === 'time') cell.textContent = format_datetime(event.time);
            if (key === 'event') {
                cell.textContent = EVENTS[event.event] ?? event.event;
                cell.classList.toggle('event-failed', event.event.endsWith('failed'));
            }
            if (key === 'email') cell.textContent = event.email ?? '';
            if (key === 'device') {
                cell.textContent = describe_device(event.user_agent);
                cell.title = event.user_agent ?? '';
            }
            if (key === 'ip') cell.textContent = event.ip ?? '';
        });
        document.getElementById('newer').disabled = offset == 0;
        document.getElementById('older').disabled = events.length < 50;
    });
}

account_form.addEventListener('submit', event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(account_form));
    post('/api/admin/account_create', values).then(data => {
        const ok = data.body.status === 'ok';
        account_message.textContent = ok ? '' : data.body.massage;
        notice.hidden = true;
        if (ok) {
            show_password(values.email, data.body.massage.password);
            account_form.reset();
            load();
        }
    });
});

only_failed.addEventListener('change', () => { offset = 0; load_events(); });
document.getElementById('newer').addEventListener('click', () => { offset -= 1; load_events(); });
document.getElementById('older').addEventListener('click', () => { offset += 1; load_events(); });

load();
