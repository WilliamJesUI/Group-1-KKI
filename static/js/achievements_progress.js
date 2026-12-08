// Apply Django-rendered progress values without placing template syntax in CSS.
document.querySelectorAll('[data-progress-percent]').forEach((bar) => {
    const percent = Number.parseFloat(bar.dataset.progressPercent);
    if (Number.isFinite(percent)) {
        bar.style.width = `${Math.min(100, Math.max(0, percent))}%`;
    }
});
