// Profile: change the password, see and log out the own sessions
const password_form = document.getElementById('password-form');
const password_message = password_form.querySelector('.form-message');

function load() {
    post('/api/account').then(data => {
        const account = data.body.massage;
        const role = account.role === 'admin' ? 'Admin, Anmeldung mit Authenticator-App' : 'Member';
        document.getElementById('account-info').textContent = `${account.email} · ${role} · seit ${format_datetime(account.created)}`;
        const columns = {device: 'Gerät', last_seen: 'Zuletzt aktiv', created: 'Angemeldet seit', ip: 'IP'};
        const rows = fill_table(document.getElementById('sessions'), columns, account.sessions, (cell, key, session) => {
            if (key === 'device') {
                cell.textContent = describe_device(session.user_agent);
                cell.title = session.user_agent ?? '';
                if (session.current) cell.appendChild(Object.assign(document.createElement('span'), {className: 'badge hint', textContent: 'dieses Gerät'}));
            }
            if (key === 'last_seen' || key === 'created') cell.textContent = format_datetime(session[key]);
            if (key === 'ip') cell.textContent = session.ip ?? '';
        });
        rows.forEach((row, i) => {
            const session = account.sessions[i];
            add_row_menu(row, [{label: 'Abmelden', icon: 'logout', danger: true, action: () => session.current ? logout() : logout_session(session.id)}]);
        });
    });
}

function logout_session(id) {
    post('/api/account/session_delete', {id}).then(load);
}

password_form.addEventListener('submit', event => {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(password_form));
    if (values.new !== values.again) {
        password_message.textContent = 'Die neuen Passwörter sind verschieden';
        return;
    }
    post('/api/account/password', {current: values.current, new: values.new}).then(data => {
        const ok = data.body.status === 'ok';
        password_message.textContent = ok ? '' : data.body.massage;
        flash(password_form, ok);
        if (ok) {
            password_form.reset();
            load();
        }
    });
});

function logout() {
    post('/api/logout').then(data => window.location.replace(data.body.massage.url));
}

document.getElementById('logout').addEventListener('click', logout);

load();
