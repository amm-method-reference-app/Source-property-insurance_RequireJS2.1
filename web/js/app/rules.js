define([], function () {
    var R = {};

    /* PINS client rules: money in whole cents, validation, display-only premium estimate, status machines.
     * Mirrors backend/pins/rules.py (checked by tools/qa/contract-check.py); the server stays authoritative.
     * ES3/ES5 only. JavaScript numbers are doubles, so amounts are limited to 11 whole digits (cents stay below 2^53 after the x100 and x35 steps). */
    var BASE_RATE_BP = 35;
    var FACTORS = { WOOD: 130, BRICK: 100, CONCRETE: 90, STEEL: 85 };
    var DEFAULT_REFERRAL_THRESHOLD = 50000000;
    var MAX_WHOLE_DIGITS = 11;
    var CLAIM_TABLE = {
        OPEN: ['INVESTIGATE', 'SETTLED', 'DENIED'],
        INVESTIGATE: ['SETTLED', 'DENIED'],
        SETTLED: ['CLOSED'],
        DENIED: ['CLOSED'],
        CLOSED: []
    };

    function RuleError(message) {
        this.name = 'RuleError';
        this.message = message;
    }
    RuleError.prototype = new Error();
    R.RuleError = RuleError;
    R.BASE_RATE_BP = BASE_RATE_BP;
    R.FACTORS = FACTORS;
    R.DEFAULT_REFERRAL_THRESHOLD = DEFAULT_REFERRAL_THRESHOLD;
    R.CLAIM_TABLE = CLAIM_TABLE;

    function fail(message) {
        throw new RuleError(message);
    }

    function allDigits(s) {
        return /^[0-9]*$/.test(s);
    }

    /* ---------------------------------------------------------------- text */
    R.requireText = function (value, label, max) {
        var t = (value === null || value === undefined) ? '' : String(value).replace(/^\s+|\s+$/g, '');
        if (t.length === 0) { fail(label + ' is required'); }
        if (t.length > max) { fail(label + ' is longer than ' + max + ' characters'); }
        return t;
    };

    R.optionalText = function (value, label, max) {
        var t = (value === null || value === undefined) ? '' : String(value).replace(/^\s+|\s+$/g, '');
        if (t.length === 0) { return null; }
        return R.requireText(t, label, max);
    };

    /* ---------------------------------------------------------------- money (cents, integer) */
    R.parseMoney = function (text, label) {
        var t = (text === null || text === undefined) ? '' : String(text).replace(/^\s+|\s+$/g, '').replace(/,/g, '');
        if (t.length === 0) { fail(label + ' is required'); }
        var dot = t.indexOf('.');
        var whole = dot < 0 ? t : t.substring(0, dot);
        var frac = dot < 0 ? '' : t.substring(dot + 1);
        if (whole.length < 1 || whole.length > MAX_WHOLE_DIGITS || frac.length > 2 || (dot >= 0 && frac.length === 0) ||
                !allDigits(whole) || !allDigits(frac)) {
            fail(label + ' is not a valid amount');
        }
        var cents = parseInt(whole, 10) * 100;
        if (frac.length > 0) { cents += parseInt((frac + '0').substring(0, 2), 10); }
        return cents;
    };

    R.parsePositive = function (text, label) {
        var c = R.parseMoney(text, label);
        if (c <= 0) { fail(label + ' must be greater than zero'); }
        return c;
    };

    R.decimal = function (cents) {
        var neg = cents < 0, c = Math.abs(cents), rest = c % 100;
        return (neg ? '-' : '') + Math.floor(c / 100) + '.' + (rest < 10 ? '0' : '') + rest;
    };

    R.display = function (cents) {
        if (cents === null || cents === undefined || cents === '') { return ''; }
        var neg = cents < 0, c = Math.abs(cents), rest = c % 100;
        var whole = String(Math.floor(c / 100)).replace(/(\d)(?=(\d{3})+$)/g, '$1,');
        return (neg ? '-' : '') + whole + '.' + (rest < 10 ? '0' : '') + rest;
    };

    /* ---------------------------------------------------------------- dates */
    function isLeap(y) {
        return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
    }

    /* yyyymmdd as a number, or -1 when the text is not a real calendar date in yyyy-MM-dd form */
    R.dateKey = function (text) {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text === null || text === undefined ? '' : String(text));
        if (!m) { return -1; }
        var y = parseInt(m[1], 10), mo = parseInt(m[2], 10), d = parseInt(m[3], 10);
        var dim = [31, isLeap(y) ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
        if (y < 1 || mo < 1 || mo > 12 || d < 1 || d > dim[mo - 1]) { return -1; }
        return y * 10000 + mo * 100 + d;
    };

    R.todayKey = function () {
        var n = new Date();
        return n.getFullYear() * 10000 + (n.getMonth() + 1) * 100 + n.getDate();
    };

    R.currentYear = function () {
        return new Date().getFullYear();
    };

    R.pastOrToday = function (text, label) {
        var k = R.dateKey(text);
        if (k < 0) { fail(label + ' must be a date in yyyy-MM-dd form'); }
        if (k > R.todayKey()) { fail(label + ' cannot be in the future'); }
        return String(text);
    };

    R.anyDate = function (text, label) {
        if (R.dateKey(text) < 0) { fail(label + ' must be a date in yyyy-MM-dd form'); }
        return String(text);
    };

    R.yearBuilt = function (text) {
        var t = (text === null || text === undefined) ? '' : String(text).replace(/^\s+|\s+$/g, '');
        if (!/^\d{1,4}$/.test(t)) { fail('Year built must be a number'); }
        var y = parseInt(t, 10);
        if (y < 1700 || y > R.currentYear()) { fail('Year built must be between 1700 and the current year'); }
        return y;
    };

    R.construction = function (value) {
        var t = (value === null || value === undefined) ? '' : String(value).replace(/^\s+|\s+$/g, '').toUpperCase();
        if (t.length === 0) { fail('Construction is required'); }
        if (!FACTORS.hasOwnProperty(t)) { fail('Unknown construction type: ' + value); }
        return t;
    };

    /* ---------------------------------------------------------------- rating estimate (display only) */
    R.ageFactor = function (yearBuilt, now) {
        var age = now - yearBuilt;
        if (age < 0) { fail('Year built is in the future'); }
        if (age <= 10) { return 90; }
        if (age <= 40) { return 100; }
        if (age <= 70) { return 115; }
        return 135;
    };

    R.deductibleCredit = function (deductible, sumInsured) {
        if (deductible < 0 || deductible >= sumInsured) { fail('Deductible must be between 0 and the sum insured'); }
        var pct = Math.floor(deductible * 100 / sumInsured);
        if (pct >= 2) { return 90; }
        if (pct >= 1) { return 95; }
        return 100;
    };

    R.estimate = function (sum, deductible, construction, yearBuilt, now, flood, threshold) {
        if (sum <= 0) { fail('Sum insured must be greater than zero'); }
        var premium = Math.floor(sum * BASE_RATE_BP / 10000);
        premium = Math.floor(premium * FACTORS[R.construction(construction)] / 100);
        premium = Math.floor(premium * R.ageFactor(yearBuilt, now) / 100);
        premium = Math.floor(premium * R.deductibleCredit(deductible, sum) / 100);
        if (flood) { premium = Math.floor(premium * 125 / 100); }
        var out = { premium: premium, referral: false, reason: null };
        if (sum >= threshold) {
            out.referral = true;
            out.reason = 'Sum insured at or above referral threshold';
        } else if (flood && R.ageFactor(yearBuilt, now) >= 135) {
            out.referral = true;
            out.reason = 'Old building in flood zone';
        }
        return out;
    };

    R.checkSumInsured = function (sum, replacement) {
        if (sum > Math.floor(replacement * 120 / 100)) { fail('Sum insured exceeds 120% of replacement value'); }
    };

    /* ---------------------------------------------------------------- status machines */
    R.canMove = function (from, to) {
        var next = CLAIM_TABLE[from];
        if (!next) { return false; }
        for (var i = 0; i < next.length; i++) {
            if (next[i] === to) { return true; }
        }
        return false;
    };

    R.isWorkable = function (status) { return status === 'OPEN' || status === 'INVESTIGATE'; };
    R.isPayable = function (status) { return status === 'OPEN' || status === 'INVESTIGATE' || status === 'SETTLED'; };
    R.canBind = function (status) { return status === 'QUOTE'; };
    R.canActivate = function (status) { return status === 'BOUND'; };
    R.canClaim = function (status) { return status === 'ACTIVE'; };

    R.checkFnol = function (lossDate, description) {
        R.pastOrToday(lossDate, 'Loss date');
        return R.requireText(description, 'Description', 400);
    };

    return R;
});
