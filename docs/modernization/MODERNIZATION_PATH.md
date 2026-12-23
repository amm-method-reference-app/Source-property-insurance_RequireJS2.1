# Modernization path (RequireJS 2.1 edition)

Target: **Vite, esbuild or Turbopack (ES modules)**.

Vite, esbuild or Turbopack: AMD `define` becomes ES `import`/`export` one file at a time (the dependency lists already say what to import), `data-main` becomes the bundler entry, r.js is dropped.

What carries over unchanged: the business rules in `rules.js` ([BUSINESS_RULES.md](BUSINESS_RULES.md)), the API contract ([API_CONTRACT.md](API_CONTRACT.md)) and the test oracle (the backend plus `tests/js/browser_test.py`, which can be pointed at the new build output).
What has to be replaced: the build configuration (`build.js` (r.js optimizer) and `package.json`; `web/js/main.js` is the `data-main` entry), the module system, and the dev loop.
Caution: the baseline for comparison is the **emulated** build, not the real RequireJS; run the real build first (see [BRING-UP](../BRING-UP.md)) before treating this edition as a baseline.
