// "Claim badge" buttons, talking to the DRF API. The form needs data-slug (see achievements.html).
(function () {
    const api = window.AchApi;
    if (!api || !api.cfg.authenticated) return;

    document.addEventListener('submit', async function (event) {
        const form = event.target.closest('[data-claim-form]');
        if (!form) return;
        event.preventDefault();

        const slug = form.dataset.slug;
        if (!slug) {
            // No slug on the form: fall back to the old page-reload behaviour
            form.submit();
            return;
        }

        const button = form.querySelector('button[type="submit"]');
        button.disabled = true;
        const url = api.cfg.claim.replace('slug-placeholder', encodeURIComponent(slug));
        const result = await api.request(url, 'POST');

        if (!result.ok) {
            button.disabled = false;
            api.toast('Could not claim badge', api.errorText(result.data, result.status), 'error');
            return;
        }

        const state = result.data.status;
        const badge = document.createElement('span');
        if (state === 'APPROVED') {
            badge.className = 'shrink-0 text-[11px] font-black uppercase tracking-[0.08em] text-brand';
            badge.textContent = 'Claimed';
        } else {
            badge.className = 'shrink-0 rounded-full bg-butter px-3 py-1 text-[11px] font-black uppercase tracking-[0.08em]';
            badge.textContent = 'Pending approval';
        }
        form.replaceWith(badge);

        let title = 'Pending';
        if (result.status === 201) title = 'Claim submitted!';
        else if (state === 'APPROVED') title = 'Already unlocked';
        api.toast(title, result.data.detail, 'success');
    });
})();