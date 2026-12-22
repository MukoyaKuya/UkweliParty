(() => {
    function setup(editor) {
        const box = editor.querySelector('input[type=hidden]');
        const upload = box.form.elements.image;
        const clear = box.form.elements.namedItem(upload.name + '-clear');
        const canvas = editor.querySelector('canvas');
        const ctx = canvas.getContext('2d');
        const tools = editor.querySelector('.slide-tools');
        const status = editor.querySelector('[role=status]');
        const zoom = tools.querySelector('input');
        const revert = tools.querySelector('[data-revert]');
        const aspects = editor.querySelector('.crop-aspects');
        const picker = aspects?.querySelector('select');
        const custom = aspects?.querySelector('span');
        const [rw, rh] = aspects?.querySelectorAll('input') || [];
        let ratio = canvas.width / canvas.height;
        const clamp = (n, max) => Math.min(Math.max(0, n), max);
        let photo, url, drag, crop, fullWidth, loading;

        function setRatio(next) {
            ratio = next;
            fullWidth = Math.min(photo.naturalWidth, photo.naturalHeight * ratio);
            if (!aspects) return;
            custom.hidden = picker.value !== 'custom';
            canvas.width = Math.max(1, Math.round(Math.min(1200, 1000 * ratio)));
            canvas.height = Math.max(1, Math.round(Math.min(1000, 1200 / ratio)));
            canvas.style.maxWidth = (58 * ratio) + 'vh';
        }

        function changeRatio() {
            const choice = picker.value;
            const [w, h] = choice === 'original' ? [photo.naturalWidth, photo.naturalHeight] :
                choice === 'custom' ? [rw.valueAsNumber, rh.valueAsNumber] : choice.split(':').map(Number);
            custom.hidden = choice !== 'custom';
            if (!(w > 0 && h > 0 && Number.isInteger(w) && Number.isInteger(h))) return;
            setRatio(w / h);
            center();
        }
        picker?.addEventListener('change', changeRatio);
        custom?.addEventListener('input', changeRatio);

        function draw() {
            const {x, y, w, h} = crop;
            if (aspects) aspects.querySelector('output').textContent = w + ' × ' + h + ' px';
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            ctx.drawImage(photo, x, y, w, h, 0, 0, canvas.width, canvas.height);
            box.value = [x, y, x + w, y + h].join(',');
            tools.querySelector('output').textContent = zoom.value + '%';
            revert.hidden = !url && box.value === editor.dataset.saved;
            revert.textContent = url ? 'Discard upload' : 'Restore saved crop';
        }

        function position(x, y, width, height = width / ratio) {
            const w = Math.max(1, Math.round(width));
            const h = Math.max(1, Math.round(height));
            crop = {
                x: clamp(Math.round(x), photo.naturalWidth - w),
                y: clamp(Math.round(y), photo.naturalHeight - h), w, h
            };
            draw();
        }

        function center() {
            zoom.value = 100;
            zoom.disabled = false;
            canvas.tabIndex = 0;
            status.hidden = true;
            position((photo.naturalWidth - fullWidth) / 2,
                (photo.naturalHeight - fullWidth / ratio) / 2, fullWidth);
        }

        function restore(value) {
            const [x, y, right, bottom] = value.split(',').map(Number);
            const w = right - x, h = bottom - y;
            const valid = x >= 0 && y >= 0 && w > 0 && h > 0 &&
                right <= photo.naturalWidth && bottom <= photo.naturalHeight;
            if (aspects) {
                const original = photo.naturalWidth / photo.naturalHeight;
                const preset = [...picker.options].find(option => {
                    const [a, b] = option.value.split(':').map(Number);
                    return Math.abs(w - h * a / b) <= 1;
                });
                picker.value = !valid || Math.abs(w - h * original) <= 1 ? 'original' : preset?.value || 'custom';
                rw.value = valid ? w : photo.naturalWidth;
                rh.value = valid ? h : photo.naturalHeight;
                setRatio(valid ? w / h : original);
            }
            if (valid && (aspects || Math.abs(w / ratio - h) <= 1)) {
                crop = {x, y, w, h};
                zoom.max = Math.max(400, Math.ceil(100 * fullWidth / w));
                zoom.value = Math.round(100 * fullWidth / w);
                draw();
            } else {
                center();
            }
        }

        function load(value) {
            drag = null;
            if (url) URL.revokeObjectURL(url);
            url = upload.files.length ? URL.createObjectURL(upload.files[0]) : null;
            box.value = url ? '' : value;
            canvas.hidden = tools.hidden = true;
            if (aspects) aspects.hidden = true;
            status.hidden = false;
            const src = clear?.checked ? null : url || editor.dataset.source;
            loading = Boolean(src);
            photo = new Image();
            if (!src) {
                status.textContent = clear?.checked ? 'Saving will remove the cover image.' : 'Choose a photo above to start cropping.';
                return;
            }
            status.textContent = 'Loading photo…';
            photo.onload = function () {
                if (this !== photo) return;
                loading = false;
                status.hidden = true;
                canvas.hidden = tools.hidden = false;
                if (aspects) aspects.hidden = false;
                else setRatio(ratio);
                zoom.disabled = false;
                canvas.tabIndex = 0;
                zoom.max = 400;
                restore(box.value);
            };
            photo.onerror = function () {
                if (this !== photo) return;
                loading = false;
                status.textContent = 'Cannot preview this photo. Choose a JPG, PNG or WebP image.';
            };
            photo.src = src;
        }

        canvas.addEventListener('pointerdown', event => {
            if (zoom.disabled || !event.isPrimary || event.button !== 0) return;
            canvas.setPointerCapture(event.pointerId);
            drag = {id: event.pointerId, x: event.clientX, y: event.clientY, start: crop};
        });
        canvas.addEventListener('lostpointercapture', () => { drag = null; });
        canvas.addEventListener('pointermove', event => {
            if (!drag || drag.id !== event.pointerId) return;
            const {x, y, w, h} = drag.start;
            position(x - (event.clientX - drag.x) * w / canvas.clientWidth,
                y - (event.clientY - drag.y) * h / canvas.clientHeight, w, h);
        });
        canvas.addEventListener('keydown', event => {
            if (zoom.disabled) return;
            const delta = {ArrowLeft: [1, 0], ArrowRight: [-1, 0], ArrowUp: [0, 1], ArrowDown: [0, -1]}[event.key];
            if (!delta) return;
            event.preventDefault();
            const step = event.shiftKey ? 20 : 1;
            position(crop.x + step * delta[0], crop.y + step * delta[1], crop.w, crop.h);
        });
        zoom.addEventListener('input', () => {
            const width = fullWidth * 100 / zoom.value;
            position(crop.x + (crop.w - width) / 2, crop.y + (crop.h - width / ratio) / 2, width);
        });
        tools.querySelector('[data-center]').addEventListener('click', center);
        revert.addEventListener('click', () => {
            upload.value = '';
            load(editor.dataset.saved);
            upload.focus();
        });
        upload.addEventListener('change', () => {
            if (upload.files.length && clear) clear.checked = false;
            load(editor.dataset.saved);
        });
        clear?.addEventListener('change', () => {
            if (clear.checked) upload.value = '';
            load(editor.dataset.saved);
        });
        box.form.addEventListener('submit', event => {
            if (aspects && !aspects.hidden && picker.value === 'custom') {
                const invalid = [rw, rh].find(input => !input.value || !input.validity.valid);
                if (invalid) {
                    event.preventDefault();
                    invalid.required = true;
                    invalid.reportValidity();
                    return;
                }
            }
            if (loading || (url && canvas.hidden)) {
                event.preventDefault();
                status.scrollIntoView({block: 'center'});
            }
        });
        load(box.value || editor.dataset.saved);
    }

    const init = () => document.querySelectorAll('.slide-editor').forEach(setup);
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
})();
