define([], function () {
    /* PINS Quote Desk - the only module that talks to the backend (XMLHttpRequest). One function per backend operation, all through
     * invoke('group/method', { arg: value }, ok, fail). Protocol: docs/CLIENT_SPEC.md section 2. The session token lives in memory only. */
    var M = {};
    var token = null;
    var pending = 0;

    function parse(text) {
        try { return JSON.parse(text); } catch (e) { return null; }
    }

    function post(path, args, ok, fail) {
        var xhr = new XMLHttpRequest();
        pending += 1;
        xhr.open('POST', path, true);
        xhr.setRequestHeader('Content-Type', 'application/json; charset=utf-8');
        if (token !== null) { xhr.setRequestHeader('X-Pins-Token', token); }
        xhr.onreadystatechange = function () {
            if (xhr.readyState !== 4) { return; }
            pending -= 1;
            var reply = parse(xhr.responseText);
            if (xhr.status === 200 && reply && reply.ok) {
                if (ok) { ok(reply.data); }
                return;
            }
            var msg = (reply && reply.message) ? reply.message : 'The server could not be reached.';
            var code = (reply && reply.code) ? reply.code : 'network';
            if (code === 'auth_required' && token !== null) {
                token = null;
                if (M.onSignedOut) { M.onSignedOut(msg); }
            }
            if (fail) { fail(msg, code); }
        };
        xhr.send(JSON.stringify(args || {}));
    }

    function invoke(route, args, ok, fail) {
        if (token === null) { if (fail) { fail('Not signed in', 'auth_required'); } return; }
        post('/api/' + route, args, ok, fail);
    }

    M.onSignedOut = null;
    M.isSignedIn = function () { return token !== null; };
    M.isBusy = function () { return pending > 0; };

    M.login = function (user, password, ok, fail) {
        post('/api/login', { username: user, password: password }, function (s) {
            token = s.token;
            invoke('auth/whoami', {}, ok, function (m, c) { token = null; if (fail) { fail(m, c); } });
        }, fail);
    };

    M.logout = function (done) {
        var finish = function () { token = null; if (done) { done(); } };
        if (token === null) { finish(); return; }
        post('/api/logout', {}, finish, finish);
    };

    M.searchCustomers = function (text, ok, fail) { invoke('customers/search', { text: text }, ok, fail); };
    M.getCustomer = function (customerId, ok, fail) { invoke('customers/get', { customer_id: customerId }, ok, fail); };
    M.searchPolicies = function (status, text, ok, fail) { invoke('policies/search', { status: status, text: text }, ok, fail); };
    M.getPolicy = function (policyId, ok, fail) { invoke('policies/get', { policy_id: policyId }, ok, fail); };
    M.quote = function (propertyId, sumInsured, deductible, effective, ok, fail) {
        invoke('policies/quote', { property_id: propertyId, sum_insured: sumInsured, deductible: deductible, effective: effective }, ok, fail);
    };
    M.bind = function (policyId, ok, fail) { invoke('policies/bind', { policy_id: policyId }, ok, fail); };
    M.activate = function (policyId, ok, fail) { invoke('policies/activate', { policy_id: policyId }, ok, fail); };

    return M;
});
