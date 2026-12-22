(() => {
    const panel = document.querySelector('.carousel-timing');
    if (!panel) return;
    const input = panel.querySelector('input[type=number]');
    const saved = Number(panel.querySelector('input[type=hidden]').value) / 1000;
    const feedback = panel.querySelector('#carousel-feedback');
    const progress = panel.querySelector('.carousel-track span');
    const presets = panel.querySelectorAll('[data-seconds]');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    let preview;

    function update() {
        const seconds = input.valueAsNumber;
        const valid = Number.isFinite(seconds) && input.validity.valid;
        presets.forEach(button => button.setAttribute('aria-pressed', String(seconds === Number(button.dataset.seconds))));
        panel.querySelector('[data-step="-0.5"]').disabled = seconds <= Number(input.min);
        panel.querySelector('[data-step="0.5"]').disabled = seconds >= Number(input.max);
        preview?.cancel();
        if (!valid) {
            feedback.textContent = 'Enter at least 2 seconds, with up to three decimal places.';
            return;
        }
        feedback.textContent = (seconds === saved ? 'Current speed' : 'Unsaved speed') +
            ' · One slide every ' + seconds + ' seconds';
        if (!reduced.matches) {
            preview = progress.animate([{transform: 'scaleX(0)'}, {transform: 'scaleX(1)'}],
                {duration: seconds * 1000, iterations: Infinity});
        }
    }
    panel.querySelectorAll('[data-step], [data-seconds]').forEach(button => {
        button.addEventListener('click', () => {
            const value = Number(button.dataset.seconds) ||
                (input.valueAsNumber || saved) + Number(button.dataset.step);
            input.value = Number(Math.min(input.max, Math.max(input.min, value)).toFixed(3));
            update();
        });
    });
    input.addEventListener('input', update);
    reduced.addEventListener('change', update);
    update();
})();
