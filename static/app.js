const reportDate = document.querySelector("#report-date");

if (!reportDate.value && !reportDate.hasAttribute("aria-invalid")) {
    const monday = new Date();
    monday.setDate(monday.getDate() - (monday.getDay() + 6) % 7);
    const month = String(monday.getMonth() + 1).padStart(2, "0");
    const day = String(monday.getDate()).padStart(2, "0");
    reportDate.value = `${monday.getFullYear()}-${month}-${day}`;
}

const sectionLinks = document.querySelectorAll(".workspace-nav a");

function markSection() {
    const target = window.location.hash || "#upload";
    for (const link of sectionLinks) {
        if (link.hash === target) {
            link.setAttribute("aria-current", "location");
        } else {
            link.removeAttribute("aria-current");
        }
    }
}

window.addEventListener("hashchange", markSection);
markSection();

const managerSelect = document.querySelector("#manager-select");

if (managerSelect) {
    const panels = document.querySelectorAll("[data-manager-panel]");
    function showManager() {
        for (const panel of panels) {
            panel.hidden = panel.id !== managerSelect.value;
        }
    }

    managerSelect.addEventListener("change", showManager);
    managerSelect.closest("[data-manager-picker]").hidden = false;
    showManager();

    for (const panel of panels) {
        const draft = panel.querySelector("[data-draft]");
        const feedback = panel.querySelector("[data-feedback]");
        const download = panel.querySelector("[data-download]");

        panel.querySelector("[data-draft-actions]").hidden = false;
        panel.querySelector("[data-copy]").addEventListener("click", async () => {
            try {
                await navigator.clipboard.writeText(draft.value);
                feedback.textContent = "Draft copied.";
            } catch {
                draft.closest("details").open = true;
                draft.focus();
                draft.select();
                feedback.textContent = "Draft selected. Press Ctrl+C or Command+C to copy.";
            }
        });

        download.addEventListener("click", () => {
            const manager = download.dataset.managerName.replace(/[^\p{L}\p{N}]+/gu, "-");
            const draftDate = document.querySelector(".report-date").dateTime;
            const url = URL.createObjectURL(new Blob([draft.value], { type: "text/plain;charset=utf-8" }));
            const link = document.createElement("a");
            link.href = url;
            link.download = `follow-ups-${manager}-${draftDate}.txt`;
            link.click();
            window.setTimeout(() => URL.revokeObjectURL(url), 1000);
            feedback.textContent = "Draft downloaded.";
        });
    }
}
