(() => {
    const panel = document.querySelector(".structure");
    if (!panel) return;
    const list = panel.querySelector("ol");
    const status = panel.querySelector('[role="status"]');
    const original = Array.from(list.children);
    // Only broadcast the confirmed order rendered by the server.
    try {
        localStorage.setItem("ukweli.homeOrder", panel.querySelector('[name="original_order"]').value);
    } catch { /* Storage may be disabled. */ }
    let drag = null;
    const form = panel.querySelector("form");
    const published = form.elements.original_order.value;
    const defaults = form.dataset.defaultOrder.split(",");
    const save = form.querySelector('[value="save"]');
    const revert = form.querySelector('[value="revert"]');

    function updateNumbers() {
        Array.from(list.children).forEach((row, i) => {
            row.querySelector(".number").textContent = String(i + 1).padStart(2, "0");
            row.querySelector("select").value = String(i + 1);
        });
    }

    function updateDraft() {
        updateNumbers();
        const order = Array.from(list.children, row => row.dataset.section).join(",");
        save.disabled = order === published;
        revert.disabled = order === defaults.join(",");
        status.textContent = save.disabled ? "" : "Unsaved changes";
    }

    revert.addEventListener("click", event => {
        event.preventDefault();
        list.append(...defaults.map(key => original.find(row => row.dataset.section === key)));
        updateDraft();
    });

    function track() {
        if (!drag) return;
        const { row, y } = drag;
        const others = Array.from(list.children).filter(item => item !== row);
        const next = others.find(item => {
            const rect = item.getBoundingClientRect();
            return y < rect.top + rect.height / 2;
        });
        if (row.nextElementSibling !== (next || null)) {
            list.insertBefore(row, next || null);
            updateNumbers();
        }
        const edge = 56;
        if (y < edge || y > innerHeight - edge) {
            const end = y < edge ? list.firstElementChild : list.lastElementChild;
            end.scrollIntoView({block: "nearest", behavior: "instant"});
        }
        drag.frame = requestAnimationFrame(track);
    }

    function finish(commit) {
        if (!drag) return;
        const { row, pointer, frame, beforeDrag } = drag;
        drag = null;
        cancelAnimationFrame(frame);
        if (list.hasPointerCapture(pointer)) list.releasePointerCapture(pointer);
        row.classList.remove("dragging");
        if (!commit) list.append(...beforeDrag);
        updateDraft();
    }

    panel.classList.add("enhanced");
    panel.querySelector(".instructions").textContent =
        "Drag a handle or choose a position. Select Save changes to publish.";
    list.addEventListener("change", event => {
        if (!event.target.matches("select")) return;
        const row = event.target.closest("li");
        const others = Array.from(list.children).filter(item => item !== row);
        list.insertBefore(row, others[Number(event.target.value) - 1] || null);
        updateDraft();
    });
    list.addEventListener("pointerdown", event => {
        if (drag || event.button !== 0 || !event.target.closest(".grip")) return;
        event.preventDefault();
        const row = event.target.closest("li");
        drag = {row, beforeDrag: Array.from(list.children), pointer: event.pointerId, y: event.clientY};
        list.setPointerCapture(event.pointerId);
        row.classList.add("dragging");
        status.textContent = "Release to place this section, or press Escape to cancel.";
        track();
    });
    list.addEventListener("pointermove", event => {
        if (drag?.pointer === event.pointerId) drag.y = event.clientY;
    });
    list.addEventListener("pointerup", event => {
        if (drag?.pointer !== event.pointerId) return;
        const bounds = list.getBoundingClientRect();
        finish(event.clientX >= bounds.left && event.clientX <= bounds.right);
    });
    list.addEventListener("lostpointercapture", () => finish(false));
    document.addEventListener("keydown", event => { if (event.key === "Escape") finish(false); });
    window.addEventListener("pageshow", event => { if (event.persisted) location.reload(); });
    updateDraft();
})();
