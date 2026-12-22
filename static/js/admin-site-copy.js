const copyInput = document.getElementById('id_replacement');
const copyPreview = document.getElementById('site-copy-preview');
const copyDefault = document.getElementById('site-copy-default');

if (copyInput && copyPreview && copyDefault) {
    copyInput.addEventListener('input', () => {
        copyPreview.textContent = copyInput.value.trim() || copyDefault.textContent;
    });
}
