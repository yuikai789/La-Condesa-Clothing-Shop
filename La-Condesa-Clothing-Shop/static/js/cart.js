(function () {
    'use strict';

    function csrfToken() {
        var meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    }

    async function request(action, payload) {
        var response;
        try {
            response = await fetch('/customer/cart', {
                method: 'POST',
                credentials: 'same-origin',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                    'X-CSRFToken': csrfToken()
                },
                body: JSON.stringify(Object.assign({ action: action }, payload || {}))
            });
        } catch (networkError) {
            throw new Error('No se pudo conectar con el servidor. Revisa tu conexión.');
        }

        var data = {};
        try {
            data = await response.json();
        } catch (parseError) {
            data = {};
        }

        if (!response.ok || data.success === false || data.error) {
            throw new Error(data.error || 'No se pudo actualizar el carrito. Inténtalo de nuevo.');
        }
        return data;
    }

    function formatMoney(value) {
        return '$' + Number(value || 0).toFixed(2);
    }

    function updateBadge(snapshot) {
        var badge = document.getElementById('cart-count-badge');
        if (!badge || !snapshot) {
            return;
        }
        var count = snapshot.item_count || 0;
        badge.textContent = count;
        badge.style.display = count > 0 ? '' : 'none';
    }

    function showFeedback(containerId, message, type) {
        var container = document.getElementById(containerId);
        if (!container) {
            return;
        }
        container.innerHTML = '';
        var alert = document.createElement('div');
        alert.className = 'alert alert-' + (type === 'error' ? 'danger' : type) +
            ' alert-dismissible fade show';
        alert.setAttribute('role', 'alert');
        alert.textContent = message;
        var close = document.createElement('button');
        close.type = 'button';
        close.className = 'btn-close';
        close.setAttribute('data-bs-dismiss', 'alert');
        alert.appendChild(close);
        container.appendChild(alert);
    }

    window.LaCondesaCart = {
        request: request,
        formatMoney: formatMoney,
        updateBadge: updateBadge,
        showFeedback: showFeedback
    };
})();
