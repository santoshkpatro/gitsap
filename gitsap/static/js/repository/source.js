// Copy buttons: <button data-copy="#id"> copies that element's value (an
// input) or its text (e.g. a <code> block) and briefly swaps its icon for a
// check mark.
for (const button of document.querySelectorAll("[data-copy]")) {
    button.addEventListener("click", async () => {
        const input = document.querySelector(button.dataset.copy);
        if (!input) return;

        await navigator.clipboard.writeText(input.value ?? input.textContent);

        const original = button.innerHTML;
        button.innerHTML = '<i data-lucide="check" aria-hidden="true"></i>';
        lucide.createIcons();
        setTimeout(() => {
            button.innerHTML = original;
        }, 1500);
    });
}
