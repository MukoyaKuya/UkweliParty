(() => {
    const form = document.getElementById('mission-form');
    if (!form) return;

    const photo = document.getElementById('mission-photo');
    const savedImage = photo.getAttribute('src');
    const upload = form.elements.banner_image;
    const remove = form.elements.clear_banner;
    const undo = document.getElementById('discard-upload');
    const status = document.getElementById('mission-status');
    const initialStatus = status.textContent.trim();
    const textFields = [...form.querySelectorAll('[data-preview]')].map(output => {
        const name = output.dataset.preview;
        const input = form.elements.namedItem(name);
        if (!input) return null;
        const count = form.querySelector('[data-count="' + name + '"]');
        const render = () => {
            output.textContent = input.value.trim();
            if (count) count.textContent = input.value.length + ' / ' + input.maxLength;
        };
        render();
        input.addEventListener('input', render);
        return input;
    }).filter(Boolean);

    function updateStatus() {
        const dirty = upload.files.length || remove?.checked ||
            textFields.some(input => input.value !== input.defaultValue);
        status.textContent = dirty ? 'Unsaved changes' : initialStatus;
    }

    let objectURL;
    const imageStatus = document.getElementById('image-status');
    function previewImage() {
        if (objectURL) URL.revokeObjectURL(objectURL);
        const file = upload.files[0];
        objectURL = file ? URL.createObjectURL(file) : null;
        const src = remove?.checked ? null : objectURL || savedImage;
        photo.hidden = !src;
        if (src) photo.src = src;
        else photo.removeAttribute('src');
        undo.hidden = !file;
        imageStatus.textContent = file ? 'Selected image · ' + file.name :
            remove?.checked ? 'Saving will remove the current image.' :
            savedImage ? 'Current banner image' : 'Default green background';
        updateStatus();
    }
    photo.addEventListener('error', () => {
        photo.hidden = true;
        imageStatus.textContent = 'Image preview unavailable. Check the image before saving.';
    });
    upload.addEventListener('change', () => {
        if (upload.files.length && remove) remove.checked = false;
        previewImage();
    });
    remove?.addEventListener('change', () => {
        if (remove.checked) upload.value = '';
        previewImage();
    });
    undo.addEventListener('click', () => {
        upload.value = '';
        previewImage();
        upload.focus();
    });
    form.addEventListener('input', updateStatus);
    form.addEventListener('invalid', event => {
        const details = event.target.closest('details');
        if (details) details.open = true;
    }, true);
    previewImage();
})();
