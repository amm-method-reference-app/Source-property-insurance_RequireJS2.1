define([], function () {
    /* PINS Quote Desk - signed-in user and permission checks. Nothing is persisted: no password, no token. */
    var M = {};
    var user = '';
    var role = '';
    var permissions = [];

    M.set = function (info) {
        user = info.username;
        role = info.role;
        permissions = info.permissions || [];
    };

    M.clear = function () {
        user = '';
        role = '';
        permissions = [];
    };

    M.can = function (perm) {
        for (var i = 0; i < permissions.length; i++) {
            if (permissions[i] === perm) { return true; }
        }
        return false;
    };

    M.describe = function () { return user ? (user + ' (' + role + ')') : 'Signed out'; };

    return M;
});
