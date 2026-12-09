// Read Django-rendered page settings from HTML attributes instead of inline JS.
const achievementsConfig = document.getElementById('achievements-api-config');

if (achievementsConfig) {
    window.ACH_API = {
        authenticated: achievementsConfig.dataset.authenticated === 'true',
        goals: achievementsConfig.dataset.goals,
        goal: achievementsConfig.dataset.goal,
        goalLog: achievementsConfig.dataset.goalLog,
        claim: achievementsConfig.dataset.claim,
    };
}

document.querySelectorAll('[data-progress-percent]').forEach((bar) => {
    const percent = Number.parseFloat(bar.dataset.progressPercent);
    if (Number.isFinite(percent)) {
        bar.style.width = `${Math.min(100, Math.max(0, percent))}%`;
    }
});
