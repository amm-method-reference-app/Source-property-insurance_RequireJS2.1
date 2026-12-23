define(['app/rules', 'app/api', 'app/session', 'app/dom'], function (rules, api, session, dom) {
    /* PINS Quote Desk - screens: sign in, customers, customer detail, quote (with client-side estimate), policies, policy detail with bind / activate.
     * All rendering goes to #app; all messages to #status. Business rules come from rules, HTTP from api, DOM access from dom. */
    var M = {};
    var state = { customers: [], policies: [], customer: null, policy: null, property: null };
    var busy = false;

    function esc(s) {
        return String(s === null || s === undefined ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
    }

    function msg(text, isError) {
        dom.setHtml('status', text ? '<p class="' + (isError ? 'err' : 'ok') + '">' + esc(text) + '</p>' : '');
    }

    function fail(m) { busy = false; msg(m, true); }

    function render(html) { dom.setHtml('app', html); }

    function todayText() {
        var k = rules.todayKey();
        var y = Math.floor(k / 10000), mo = Math.floor(k / 100) % 100, d = k % 100;
        return y + '-' + (mo < 10 ? '0' : '') + mo + '-' + (d < 10 ? '0' : '') + d;
    }

    function bar() {
        return '<div class="bar"><span id="who">' + esc(session.describe()) + '</span> ' +
            '<button data-act="nav-customers">Customers</button> <button data-act="nav-policies">Policies</button> <button data-act="logout">Sign out</button></div>';
    }

    /* ------------------------------------------------------------ sign in / out */
    function showLogin() {
        render('<h2>PINS Quote Desk</h2><p class="note">Synthetic training system. Demo users demo01 to demo12.</p>' +
            '<label>User name <input id="user" type="text" autocomplete="off"></label>' +
            '<label>Password <input id="pass" type="password" autocomplete="off"></label>' +
            '<button data-act="login">Sign in</button>');
    }

    function doLogin() {
        if (busy) { return; }
        var u = dom.val('user').replace(/^\s+|\s+$/g, '');
        var p = dom.val('pass');
        if (u.length === 0 || p.length === 0) { msg('User name and password are required.', true); return; }
        busy = true;
        msg('Signing in...', false);
        api.login(u, p, function (info) {
            busy = false;
            session.set(info);
            msg('', false);
            showCustomers();
        }, function () { busy = false; msg('Login failed', true); });
    }

    function doLogout() {
        api.logout(function () {
            session.clear();
            state.customers = []; state.policies = []; state.customer = null; state.policy = null; state.property = null;
            msg('', false);
            showLogin();
        });
    }

    /* ------------------------------------------------------------ customers */
    function showCustomers() {
        render(bar() + '<h2>Customers</h2><label>Name or reference <input id="q" type="text"></label> <button data-act="find-customers">Search</button><div id="list"></div>');
    }

    function findCustomers() {
        api.searchCustomers(dom.val('q'), function (rows) {
            state.customers = rows;
            var h = '<p>' + rows.length + ' customer(s)</p><ul>';
            for (var i = 0; i < rows.length; i++) {
                h += '<li><button data-act="open-customer" data-idx="' + i + '">' + esc(rows[i].full_name) + '</button> ' + esc(rows[i].customer_ref) + '</li>';
            }
            dom.setHtml('list', h + '</ul>');
        }, fail);
    }

    function openCustomer(idx) {
        var row = state.customers[idx];
        if (!row) { return; }
        api.getCustomer(row.customer_id, function (c) {
            state.customer = c;
            var h = bar() + '<h2 id="cust-title">' + esc(c.full_name) + '</h2><p>' + esc(c.customer_ref) + ' ' + esc(c.email) + '</p><h3>Properties</h3><ul>';
            var i;
            for (i = 0; i < c.properties.length; i++) {
                var p = c.properties[i];
                h += '<li>' + esc(p.address_line) + ', ' + esc(p.city) + ' ' + esc(p.construction) + ' ' + esc(p.year_built) + (String(p.flood_zone) === 'Y' ? ' (flood zone)' : '') +
                    (session.can('POLICY_QUOTE') ? ' <button data-act="quote-form" data-idx="' + i + '">Quote</button>' : '') + '</li>';
            }
            if (c.properties.length === 0) { h += '<li>none</li>'; }
            h += '</ul><h3>Policies</h3><ul>';
            for (i = 0; i < c.policies.length; i++) {
                var q = c.policies[i];
                h += '<li><button data-act="open-policy-of-customer" data-idx="' + i + '">' + esc(q.policy_no) + '</button> ' + esc(q.status) + ' premium ' + rules.display(q.premium) + '</li>';
            }
            if (c.policies.length === 0) { h += '<li>none</li>'; }
            render(h + '</ul>');
        }, fail);
    }

    /* ------------------------------------------------------------ quote */
    function showQuoteForm(idx) {
        var p = state.customer ? state.customer.properties[idx] : null;
        if (!p) { return; }
        if (!session.can('POLICY_QUOTE')) { msg('Your role cannot quote.', true); return; }
        state.property = p;
        render(bar() + '<h2 id="quote-title">Quote: ' + esc(p.address_line) + '</h2><p>' + esc(p.construction) + ', built ' + esc(p.year_built) + '</p>' +
            '<label>Sum insured <input id="sum" type="text"></label><label>Deductible <input id="ded" type="text"></label>' +
            '<label>Effective date <input id="eff" type="text" value="' + todayText() + '"></label>' +
            '<button data-act="estimate">Estimate</button> <button data-act="quote">Create quote</button><div id="estimate"></div>');
    }

    /* validates the form and returns { sum, ded, eff, est } or null after showing the reason */
    function readQuoteForm() {
        var p = state.property;
        try {
            var sum = rules.parsePositive(dom.val('sum'), 'Sum insured');
            var ded = rules.parseMoney(dom.val('ded'), 'Deductible');
            var eff = rules.anyDate(dom.val('eff').replace(/^\s+|\s+$/g, ''), 'Effective date');
            var est = rules.estimate(sum, ded, p.construction, p.year_built, rules.currentYear(), String(p.flood_zone) === 'Y', rules.DEFAULT_REFERRAL_THRESHOLD);
            return { sum: sum, ded: ded, eff: eff, est: est };
        } catch (e) {
            if (e && e.name === 'RuleError') { msg(e.message, true); return null; }
            throw e;
        }
    }

    function showEstimate() {
        var f = readQuoteForm();
        if (!f) { return; }
        msg('', false);
        dom.setHtml('estimate', '<p id="est">Estimated premium ' + rules.display(f.est.premium) + (f.est.referral ? ' - referral: ' + esc(f.est.reason) : '') + ' (the server premium is authoritative)</p>');
    }

    function submitQuote() {
        if (busy) { return; }
        var f = readQuoteForm();
        if (!f) { return; }
        busy = true;
        api.quote(state.property.property_id, rules.decimal(f.sum), rules.decimal(f.ded), f.eff, function (id) {
            busy = false;
            msg('Quote policy id ' + id + ' created.', false);
        }, fail);
    }

    /* ------------------------------------------------------------ policies */
    function showPolicies() {
        render(bar() + '<h2>Policies</h2><label>Status <input id="st" type="text" placeholder="QUOTE, BOUND, ACTIVE"></label> <button data-act="find-policies">Search</button><div id="plist"></div>');
    }

    function findPolicies() {
        var st = dom.val('st').replace(/\s+/g, '');
        api.searchPolicies(st === '' ? null : st.toUpperCase(), null, function (rows) {
            state.policies = rows;
            var h = '<p>' + rows.length + ' policy(ies)</p><ul>';
            for (var i = 0; i < rows.length; i++) {
                h += '<li><button data-act="open-policy" data-idx="' + i + '">' + esc(rows[i].policy_no) + '</button> ' + esc(rows[i].status) + ' ' + esc(rows[i].customer) + ' premium ' + rules.display(rows[i].premium) + '</li>';
            }
            dom.setHtml('plist', h + '</ul>');
        }, fail);
    }

    function openPolicyId(policyId) {
        api.getPolicy(policyId, function (p) {
            state.policy = p;
            var can = session.can('POLICY_BIND');
            var h = bar() + '<h2 id="pol-title">' + esc(p.policy_no) + ' ' + esc(p.status) + '</h2><p>Sum insured ' + rules.display(p.sum_insured) + ', deductible ' + rules.display(p.deductible) +
                ', premium ' + rules.display(p.premium) + ', ' + esc(p.effective_date) + ' to ' + esc(p.expiry_date) + '</p>' +
                '<button data-act="bind"' + (can && rules.canBind(p.status) ? '' : ' disabled') + '>Bind</button> ' +
                '<button data-act="activate"' + (can && rules.canActivate(p.status) ? '' : ' disabled') + '>Activate</button><h3>History</h3><ul>';
            for (var i = 0; i < p.events.length; i++) { h += '<li>' + esc(p.events[i].event_type) + ' ' + esc(p.events[i].detail) + '</li>'; }
            render(h + '</ul>');
        }, fail);
    }

    function policyStep(bindIt) {
        var p = state.policy;
        if (!p || busy) { return; }
        if (!session.can('POLICY_BIND')) { msg('Your role cannot bind or activate.', true); return; }
        if (bindIt && !rules.canBind(p.status)) { msg('Only a QUOTE can be bound.', true); return; }
        if (!bindIt && !rules.canActivate(p.status)) { msg('Only a BOUND policy can be activated.', true); return; }
        busy = true;
        var done = function () { busy = false; openPolicyId(p.policy_id); msg(bindIt ? 'Policy bound.' : 'Policy activated.', false); };
        if (bindIt) { api.bind(p.policy_id, done, fail); } else { api.activate(p.policy_id, done, fail); }
    }

    /* ------------------------------------------------------------ dispatch */
    function handle(act, idx) {
        if (act === 'login') { doLogin(); }
        else if (act === 'logout') { doLogout(); }
        else if (act === 'nav-customers') { msg('', false); showCustomers(); }
        else if (act === 'nav-policies') { msg('', false); showPolicies(); }
        else if (act === 'find-customers') { findCustomers(); }
        else if (act === 'open-customer') { openCustomer(parseInt(idx, 10)); }
        else if (act === 'quote-form') { showQuoteForm(parseInt(idx, 10)); }
        else if (act === 'estimate') { showEstimate(); }
        else if (act === 'quote') { submitQuote(); }
        else if (act === 'find-policies') { findPolicies(); }
        else if (act === 'open-policy') { openPolicyId(state.policies[parseInt(idx, 10)].policy_id); }
        else if (act === 'open-policy-of-customer') { openPolicyId(state.customer.policies[parseInt(idx, 10)].policy_id); }
        else if (act === 'bind') { policyStep(true); }
        else if (act === 'activate') { policyStep(false); }
    }

    M.start = function () {
        dom.ready(function () {
            api.onSignedOut = function (m) { session.clear(); showLogin(); msg(m, true); };
            dom.onClick('app', handle);
            showLogin();
        });
    };

    return M;
});
