// Tabs: inside a [data-tabs] container, each [data-tab="x"] button shows
// the [data-tab-pane="x"] panel. data-tabs-remember="key" keeps the last
// choice in localStorage (e.g. HTTPS vs SSH).
for (const group of document.querySelectorAll("[data-tabs]")) {
    const tabs = group.querySelectorAll("[data-tab]");
    const panes = group.querySelectorAll("[data-tab-pane]");
    const storageKey = group.dataset.tabsRemember && `gitsap:${group.dataset.tabsRemember}`;

    const show = (name) => {
        for (const tab of tabs) {
            const active = tab.dataset.tab === name;
            tab.classList.toggle("active", active);
            tab.setAttribute("aria-selected", active);
        }
        for (const pane of panes) pane.hidden = pane.dataset.tabPane !== name;
    };

    for (const tab of tabs) {
        tab.addEventListener("click", () => {
            show(tab.dataset.tab);
            if (storageKey) localStorage.setItem(storageKey, tab.dataset.tab);
        });
    }

    const remembered = storageKey && localStorage.getItem(storageKey);
    if (remembered && group.querySelector(`[data-tab="${CSS.escape(remembered)}"]`)) show(remembered);
}

// Branch/tag switcher: Branches/Tags tabs + search filtering both lists.
for (const picker of document.querySelectorAll("[data-revision-picker]")) {
    const search = picker.querySelector("[data-revision-search]");
    const panes = picker.querySelectorAll("[data-tab-pane]");

    const filter = () => {
        const query = search.value.trim().toLowerCase();
        for (const pane of panes) {
            const items = pane.querySelectorAll(".revision-item");
            let shown = 0;
            for (const item of items) {
                const match = item.dataset.name.includes(query);
                item.hidden = !match;
                shown += match;
            }
            const empty = pane.querySelector(".revision-empty");
            empty.hidden = shown > 0;
            if (items.length) empty.textContent = "Nothing to show";
        }
    };

    // Switching tabs (handled below) keeps the cursor in the search box.
    for (const tab of picker.querySelectorAll("[data-tab]")) {
        tab.addEventListener("click", () => search.focus());
    }

    search.addEventListener("input", filter);
    // Enter opens the first visible match in the open tab.
    search.addEventListener("keydown", (event) => {
        if (event.key !== "Enter") return;
        event.preventDefault();
        picker.querySelector("[data-tab-pane]:not([hidden]) .revision-item:not([hidden])")?.click();
    });
    // Focus the search box whenever the menu opens.
    const toggle = picker.previousElementSibling;
    toggle.addEventListener("click", () => setTimeout(() => search.focus(), 50));
}

// Copy buttons: data-copy="#input-id" copies that input's value.
for (const button of document.querySelectorAll("[data-copy]")) {
    button.addEventListener("click", async () => {
        const input = document.querySelector(button.dataset.copy);
        try {
            await navigator.clipboard.writeText(input.value);
        } catch {
            // The Clipboard API needs HTTPS or localhost; fall back on plain HTTP.
            input.select();
            document.execCommand("copy");
        }
        // The button holds a copy icon and a hidden check: show the check for 1.5s.
        const copyIcon = button.querySelector(".lucide-copy");
        const checkIcon = button.querySelector(".lucide-check");
        copyIcon.classList.add("d-none");
        checkIcon.classList.remove("d-none");
        setTimeout(() => {
            copyIcon.classList.remove("d-none");
            checkIcon.classList.add("d-none");
        }, 1500);
    });
}
