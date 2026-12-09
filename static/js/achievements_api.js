// Shared helpers for the achievements pages. Loaded before achievements_goals_api.js
// and achievements_claim_api.js. Endpoint URLs come from window.ACH_API (see achievements.html).
(function () {
    const cfg = window.ACH_API || {};

    function getCookie(name) {
        const prefix = `${name}=`;
        const cookie = document.cookie.split(';').map(value => value.trim())
            .find(value => value.startsWith(prefix));
        return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : null;
    }

    function escapeHtml(value) {
        return String(value ?? '').replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;').replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;').replaceAll("'", '&#39;');
    }

    // A small self-contained toast. If your project already has a toast function,
    // replace the body of this function with a call to it.
    function toast(title, message, kind) {
        let host = document.getElementById('ach-toasts');
        if (!host) {
            host = document.createElement('div');
            host.id = 'ach-toasts';
            host.setAttribute('role', 'status');
            host.setAttribute('aria-live', 'polite');
            host.style.cssText = 'position:fixed;right:16px;bottom:16px;z-index:9999;'
                + 'display:flex;flex-direction:column;gap:8px;width:340px;max-width:calc(100vw - 32px)';
            document.body.appendChild(host);
        }
        const item = document.createElement('div');
        const background = kind === 'error' ? '#ffd9d9' : '#d9f7e0';
        item.style.cssText = 'border:2px solid #1a1a1a;border-radius:16px;padding:12px 16px;'
            + `font-size:14px;color:#1a1a1a;background:${background}`;
        item.innerHTML = `<strong style="display:block;font-weight:800">${escapeHtml(title)}</strong>`
            + (message ? `<span>${escapeHtml(message)}</span>` : '');
        host.appendChild(item);
        setTimeout(() => item.remove(), 4000);
    }

    // Returns { ok, status, data } and never throws, so callers can just check ok.
    async function request(url, method, payload) {
        let response;
        try {
            response = await fetch(url, {
                method,
                headers: {
                    Accept: 'application/json',
                    'Content-Type': 'application/json',
                    'X-CSRFToken': getCookie('csrftoken') || '',
                },
                body: payload === undefined ? undefined : JSON.stringify(payload),
            });
        } catch (error) {
            return { ok: false, status: 0, data: { detail: 'Network error. Check your connection and try again.' } };
        }
        // 204 (delete) has no body, so never call .json() on it
        const data = response.status === 204 ? null : await response.json().catch(() => ({}));
        return { ok: response.ok, status: response.status, data };
    }

    // DRF errors look like {"title": ["..."]} or {"detail": "..."}
    function errorText(data, status) {
        const parts = Object.values(data || {}).flat().filter(value => typeof value === 'string');
        return parts.join(' ') || `Request failed (HTTP ${status}).`;
    }

    window.AchApi = { cfg, getCookie, escapeHtml, toast, request, errorText };
})();