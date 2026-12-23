# Known limitations (RequireJS 2.1 edition)

* **The real RequireJS was never run**; the build in the tests is a Python emulation without minification.
* Pinned versions come from memory and are unverified; old tool versions may not run on current Node.
* Small client: 9 operations, no customer editing, no claims, no offline mode.
* The quote form estimates with the selected property's data; the server premium is authoritative.
* The backend is a demo: loopback only, no TLS, demo-grade passwords. Do not expose it to a network.
* Money is whole cents on the wire; amounts are limited to 11 whole digits in the client.
* Only Microsoft Edge was used; no phones or other browsers.
