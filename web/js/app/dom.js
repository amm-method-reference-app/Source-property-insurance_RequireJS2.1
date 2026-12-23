define([], function () {
    /* PINS Quote Desk - the only module that touches the DOM (plain DOM API, no library). */
    var M = {};

    M.ready = function (fn) {
        if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', fn); } else { fn(); }
    };

    M.setHtml = function (id, html) { document.getElementById(id).innerHTML = html; };

    M.val = function (id) {
        var e = document.getElementById(id);
        return e ? String(e.value) : '';
    };

    M.setVal = function (id, value) {
        var e = document.getElementById(id);
        if (e) { e.value = value; }
    };

    /* one delegated click handler on a container: fn(action, index) for the nearest element carrying data-act */
    M.onClick = function (id, fn) {
        document.getElementById(id).addEventListener('click', function (ev) {
            var t = ev.target;
            while (t && t.getAttribute && !t.getAttribute('data-act')) { t = t.parentNode; }
            if (t && t.getAttribute && !t.disabled) { fn(t.getAttribute('data-act'), t.getAttribute('data-idx')); }
        });
    };

    return M;
});
