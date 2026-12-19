// Login: email and password, admins then enter the code from their authenticator app or set it up first
const password_form = document.getElementById('password-form');
const totp_form = document.getElementById('totp-form');
const setup = document.getElementById('totp-setup');
const description = document.getElementById('login-description');
const message = document.getElementById('login-message');
const default_description = description.textContent;

function answer(data) {
    if (data.body.status !== 'ok') {
        message.textContent = data.body.massage;
        return null;
    }
    message.textContent = '';
    if (data.body.massage.url) {
        window.location.replace(data.body.massage.url);
        return null;
    }
    return data.body.massage;
}

function show_step(step) {
    password_form.hidden = step !== null;
    totp_form.hidden = step === null;
    setup.hidden = step !== 'totp_setup';
    description.textContent = {
        totp: 'Gib den Code aus deiner Authenticator-App ein.',
        totp_setup: 'Admins melden sich zusätzlich mit einem Code aus einer Authenticator-App an (z. B. Google Authenticator, Aegis oder Passwörter auf dem iPhone). Scanne den QR-Code damit und gib den ersten Code ein.',
    }[step] ?? default_description;
    totp_form.code.value = '';
    (step === null ? password_form.password : totp_form.code).focus();
}

password_form.addEventListener('submit', event => {
    event.preventDefault();
    post('/api/login', {email: password_form.email.value, password: password_form.password.value}).then(data => {
        const result = answer(data);
        if (!result) return;
        if (result.step === 'totp_setup') {
            document.getElementById('totp-qr').innerHTML = result.qr;
            document.getElementById('totp-link').href = result.uri;
            document.getElementById('totp-secret').textContent = result.secret.match(/.{1,4}/g).join(' ');
        }
        show_step(result.step);
    });
});

totp_form.addEventListener('submit', event => {
    event.preventDefault();
    post('/api/login/totp', {code: totp_form.code.value}).then(answer);
});

document.getElementById('back').addEventListener('click', () => {
    message.textContent = '';
    show_step(null);
});
