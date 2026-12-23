# Bring-up guide (RequireJS 2.1 edition)

The real RequireJS was never run. **Send the first real error back** so fixes use real output.

## 1. Start the backend (verified)
```powershell
$env:PINS_DEMO_PASSWORD = '<choose a 10+ character password with letters and digits>'
./scripts/setup.ps1
./scripts/run.ps1
```
Loopback only (127.0.0.1:8085). The backend serves `web/`.

## 2. Build with the real tool (not done here)
```
./scripts/run.ps1            # then browse http://127.0.0.1:8085/ : no build is needed
npm install                  # only for the optimizer
node node_modules/requirejs/bin/r.js -o build.js
```

## 3. Likely failure points
r.js option names; stale AMD ids after renames (the checker catches wrong ids).
