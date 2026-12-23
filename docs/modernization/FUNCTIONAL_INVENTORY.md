# Functional inventory (RequireJS 2.1 edition)

| Workflow | Client entry | Backend operations | Client-side rules | State |
| --- | --- | --- | --- | --- |
| Sign in / out | `ui` login, logout | `/api/login`, `/api/logout`, `auth/whoami` | both fields required | Run in Edge (build emulated) |
| Customer search and detail | `ui` find-customers, open-customer | `customers/search`, `customers/get` | none | Run in Edge |
| Quote | `ui` quote-form, estimate, quote | `policies/quote` | sum, deductible, date, estimate | Run in Edge |
| Policy search and detail | `ui` find-policies, open-policy | `policies/search`, `policies/get` | none | Run in Edge |
| Bind / activate | `ui` bind, activate | `policies/bind`, `policies/activate` | status machine, permission | Run in Edge |

Not implemented: customer create/edit, claims, billing, reports, administration (the shared backend has them). Contract: [API_CONTRACT.md](API_CONTRACT.md).
