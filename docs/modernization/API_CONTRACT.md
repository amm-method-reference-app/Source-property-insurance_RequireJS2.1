# API contract used by the RequireJS 2.1 client (derived from `web/js/app/api.js`)

`POST /api/<group>/<method>`, JSON body, header `X-Pins-Token` (from `POST /api/login`), reply `{"ok":true,"data":...}` or `{"ok":false,"code":"...","message":"..."}`. Money: decimal strings in requests, integer cents in replies. Protocol: [../CLIENT_SPEC.md](../CLIENT_SPEC.md).

| Route | Arguments sent |
| --- | --- |
| `auth/whoami` | (none) |
| `customers/get` | customer_id |
| `customers/search` | text |
| `group/method` | arg |
| `policies/activate` | policy_id |
| `policies/bind` | policy_id |
| `policies/get` | policy_id |
| `policies/quote` | property_id, sum_insured, deductible, effective |
| `policies/search` | status, text |
| `POST /api/login` | username, password |
| `POST /api/logout` | (none) |
