// Submit the branch switcher as soon as a branch is picked.
for (const select of document.querySelectorAll("select[data-autosubmit]")) {
    select.addEventListener("change", () => select.form.submit());
}
