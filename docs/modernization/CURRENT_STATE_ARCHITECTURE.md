# Current-state architecture (RequireJS 2.1 edition)

```
Browser: index.html -> none needed to run; `web/dist/main.min.js` only if r.js is run
  modules: rules | api (XMLHttpRequest) | session | dom | ui (screens, handlers)   [web/js/app/*.js as AMD modules (`define([deps], function (params) {...})`)]
        |  same-origin HTTP POST /api/<group>/<method>, JSON, X-Pins-Token
        v
PINS backend (Python 3 stdlib, 127.0.0.1:8085, also serves web/) -> SQLite
```

Build: `build.js` (r.js optimizer) and `package.json`; `web/js/main.js` is the `data-main` entry. Output goes to `web/`, which the backend serves. The token lives in memory only; no cookies, no storage.
