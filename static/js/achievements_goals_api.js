// Goal dialogs backed by the achievements DRF API.
(function () {
    const api = window.AchApi;
    if (!api || !api.cfg.authenticated) return;

    const goalModal = document.getElementById('goal-modal');
    const goalForm = document.getElementById('goal-form');
    const logModal = document.getElementById('log-modal');
    const logForm = document.getElementById('log-form');
    const deleteModal = document.getElementById('delete-goal-modal');
    const deleteForm = document.getElementById('delete-goal-form');
    if (!goalForm || !logForm || !deleteForm) return;

    function setErrors(form, data, status) {
        form.querySelectorAll('[data-error-for]').forEach((node) => {
            node.textContent = '';
            node.classList.add('hidden');
        });
        form.querySelectorAll('[aria-invalid]').forEach((node) => node.removeAttribute('aria-invalid'));

        const fields = data && typeof data === 'object' ? data : {};
        let displayed = false;
        Object.entries(fields).forEach(([field, messages]) => {
            const target = form.querySelector(`[data-error-for="${field}"]`)
                || form.querySelector('[data-error-for="__all__"]');
            if (!target) return;
            target.textContent = Array.isArray(messages)
                ? messages.map((message) => typeof message === 'string' ? message : message.message || '').join(' ')
                : String(messages);
            target.classList.remove('hidden');
            const input = form.elements[field];
            if (input) input.setAttribute('aria-invalid', 'true');
            displayed = true;
        });

        if (!displayed) {
            const target = form.querySelector('[data-error-for="__all__"]');
            if (target) {
                target.textContent = api.errorText(fields, status);
                target.classList.remove('hidden');
            }
        }
    }

    function clearErrors(form) {
        setErrors(form, {}, 0);
    }

    function goalUrl(id) {
        return api.cfg.goal.replace(/0\/?$/, `${id}/`);
    }

    function logUrl(id) {
        return api.cfg.goalLog.replace(/0\/log\/?$/, `${id}/log/`);
    }

    function openGoal(card) {
        clearErrors(goalForm);
        goalForm.reset();
        const editing = Boolean(card);
        goalForm.dataset.goalId = editing ? card.dataset.goalCard : '';
        document.getElementById('goal-modal-title').textContent = editing ? 'Edit goal' : 'Start a goal';
        document.getElementById('goal-submit').textContent = editing ? 'Save changes' : 'Start goal';
        if (editing) {
            goalForm.elements.title.value = card.dataset.title;
            goalForm.elements.plant.value = card.dataset.plant;
            goalForm.elements.plant.dispatchEvent(new Event('change', { bubbles: true }));
            goalForm.elements.target.value = card.dataset.target;
            goalForm.elements.finish_by.value = card.dataset.finishBy;
            goalForm.elements.reason.value = card.dataset.reason;
        }
        goalModal.showPopover();
    }

    function today() {
        const date = new Date();
        date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
        return date.toISOString().slice(0, 10);
    }

    document.addEventListener('click', (event) => {
        const button = event.target.closest('[data-goal-new], [data-goal-edit], [data-goal-log], [data-goal-delete]');
        if (!button) return;
        const card = button.closest('[data-goal-card]');

        if (button.hasAttribute('data-goal-new')) {
            openGoal(null);
        } else if (button.hasAttribute('data-goal-edit')) {
            openGoal(card);
        } else if (button.hasAttribute('data-goal-log')) {
            clearErrors(logForm);
            logForm.reset();
            logForm.dataset.goalId = card.dataset.goalCard;
            logForm.elements.date.value = today();
            document.getElementById('log-subtitle').textContent = `${card.dataset.title} · ${card.querySelector('[data-done]').textContent} of ${card.dataset.target} done`;
            logModal.showPopover();
        } else {
            deleteForm.dataset.goalId = card.dataset.goalCard;
            deleteModal.querySelector('[data-delete-title]').textContent = card.dataset.title;
            deleteModal.showPopover();
        }
    });

    goalForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        clearErrors(goalForm);
        const button = goalForm.querySelector('[type="submit"]');
        button.disabled = true;
        const payload = {
            title: goalForm.elements.title.value,
            plant: Number(goalForm.elements.plant.value),
            target: Number(goalForm.elements.target.value),
            finish_by: goalForm.elements.finish_by.value || null,
            reason: goalForm.elements.reason.value,
        };
        const id = goalForm.dataset.goalId;
        const result = await api.request(id ? goalUrl(id) : api.cfg.goals, id ? 'PATCH' : 'POST', payload);
        button.disabled = false;
        if (!result.ok) {
            setErrors(goalForm, result.data, result.status);
            return;
        }
        goalModal.hidePopover();
        window.location.reload();
    });

    logForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        clearErrors(logForm);
        const button = logForm.querySelector('[type="submit"]');
        button.disabled = true;
        const result = await api.request(logUrl(logForm.dataset.goalId), 'POST', {
            amount: Number(logForm.elements.amount.value),
            date: logForm.elements.date.value,
            note: logForm.elements.note.value,
        });
        button.disabled = false;
        if (!result.ok) {
            setErrors(logForm, result.data, result.status);
            return;
        }
        logModal.hidePopover();
        window.location.reload();
    });

    deleteForm.addEventListener('submit', async (event) => {
        event.preventDefault();
        const button = deleteForm.querySelector('[type="submit"]');
        button.disabled = true;
        const result = await api.request(goalUrl(deleteForm.dataset.goalId), 'DELETE');
        button.disabled = false;
        if (!result.ok) {
            api.toast('Could not delete goal', api.errorText(result.data, result.status), 'error');
            return;
        }
        deleteModal.hidePopover();
        window.location.reload();
    });

    document.querySelectorAll('#goal-form input[type="date"], #log-form input[type="date"]').forEach((input) => {
        input.addEventListener('click', () => input.showPicker?.());
    });
})();
