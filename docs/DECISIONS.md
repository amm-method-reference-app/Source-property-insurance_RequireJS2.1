# Decisions and sources (RequireJS 2.1 edition)

Web **search was unavailable** in the build session. Facts come from pages fetched directly on 2026-12-21 (Wikipedia, and the official download sites for the vendored files): secondary sources only, nothing was checked against project documentation.

## Era and version facts used
* Checked against the public npm registry on 2026-12-21: every pinned package version in package.json exists there (several declare old Node engines such as >= 0.8.0). That shows the versions exist, **not** that they install or run on any particular Node.
* Asynchronous module definition (AMD) is a specification for JavaScript that defines an API for modules and their dependencies and loads them asynchronously (Wikipedia). No RequireJS article could be fetched (404), so RequireJS history is UNVERIFIED.
* `require.js` 2.1.22 was downloaded from requirejs.org, hashed (SHA-256 `BEEC98D383E6249C59C306DCA3810F332BB8804EF60DB6C89F245A3C6FC396CA`, 15,825 bytes) and stored unmodified; its header says RequireJS 2.1.22 (MIT or new BSD).

## Choices
* AMD with `define(['app/x'], function (x) {...})` and a `data-main` entry, the canonical RequireJS shape; module ids are `app/<name>` under `baseUrl: js`.
* The real library is bundled and exercised by the browser test, so the module loading is verified; only the optimizer is not.
* `build.js` is the r.js config an era project would ship.

## Deviations
* No Node.js or npm was installed (the owner chose source-complete only), so **the real RequireJS was never run**; the tests use a Python emulation of the build step.
* The requested era is 2010-2018; only the profile in the title is implemented.
* Backend reused unchanged from the other PINS editions. The client is deliberately small (9 operations).
