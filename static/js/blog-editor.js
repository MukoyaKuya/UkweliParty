(() => {
    const root = document.querySelector('.post-workspace');
    if (!root) return;
    const publish = root.querySelector('#id_is_published');
    const status = root.querySelector('#post-status');
    const save = document.querySelector('button[form="blogpost_form"][name="_save"]');
    function visibility() {
        const live = publish?.checked ?? false;
        status.textContent = live ? 'Public on save' : 'Draft';
        status.classList.toggle('live', live);
        if (publish) {
            root.querySelector('#post-visibility').textContent = live
                ? 'Saving makes this article visible to everyone.'
                : 'Saving keeps this article private. Turn on publishing when it’s ready.';
        }
        if (save) save.textContent = live ? (publish.defaultChecked ? 'Save changes' : 'Publish post') : 'Save draft';
    }
    publish?.addEventListener('change', visibility);
    visibility();
    for (const field of root.querySelectorAll('#id_title, #id_excerpt, #id_content')) {
        const count = document.createElement('div');
        count.className = 'post-count';
        field.after(count);
        const update = () => {
            if (field.id === 'id_content') {
                const words = field.value.match(/\S+/g)?.length || 0;
                count.textContent = words + (words === 1 ? ' word' : ' words') +
                    (words ? ' · ' + Math.max(1, Math.floor(words / 200)) + ' min read' : '');
            } else {
                count.textContent = field.value.length + ' / ' + field.maxLength;
            }
        };
        field.addEventListener('input', update);
        update();
    }
})();
