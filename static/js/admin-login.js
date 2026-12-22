document.addEventListener('DOMContentLoaded', () => {
    const password = document.getElementById('id_password');
    const toggle = document.querySelector('.password-toggle');
    if (!password || !toggle) return;
    toggle.hidden = false;
    toggle.addEventListener('click', () => {
        const showing = password.type === 'password';
        password.type = showing ? 'text' : 'password';
        toggle.setAttribute('aria-pressed', String(showing));
        toggle.setAttribute('aria-label', showing ? 'Hide password' : 'Show password');
    });
});
