# HK-Link Logistics Management System (LMS)

![tests](https://github.com/yiadguy-cmyk/HK-Link-LMS/actions/workflows/tests.yml/badge.svg)

A parcel tracking and fleet dispatch system for a Hong Kong courier, built for the
COMP 3500SEF Software Engineering group project. Three roles share one shipment
lifecycle: `Order Created → Picked Up → Sorting Hub → Out for Delivery → Delivered`.

| Role | Can do |
|---|---|
| Customer (no sign-in) | track a parcel by its tracking ID, read the checkpoint timeline, get a clear 404 for unknown IDs |
| Administrator | KPI dashboard, shipment CRUD, driver assignment with vehicle-capacity checks, stage advance, database export / reset |
| Driver | see only their own manifest, advance the stage of their own parcels |

## Quick start

```bash
git clone https://github.com/yiadguy-cmyk/HK-Link-LMS.git
cd HK-Link-LMS

python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open <http://127.0.0.1:5000>. On Windows you can also run `start_windows.bat`.

Debug mode is off by default; set `LMS_DEBUG=1` to enable the Flask debugger.

### Demo accounts

| Role | Username | Password | Assigned driver |
|---|---|---|---|
| Administrator | `admin` | `admin123` | — |
| Driver | `driver_hui` | `driver123` | DRV-308 (Hui Ka Hing) |
| Driver | `driver_chan` | `driver123` | DRV-101 (Chan Tai Man) |
| Driver | `driver_wong` | `driver123` | DRV-204 (Wong Ka Wai) |
| Driver | `driver_ho` | `driver123` | DRV-402 (Ho Wan Sze) |

These accounts are seeded demo data, not production credentials.

## Tests

```bash
pip install -r requirements-dev.txt
pytest                    # 35 passed
```

A system-level check of the running server (start `python app.py` first):

```powershell
.\scripts\smoke_test.ps1  # 10 checks: login, CRUD, capacity, lifecycle, lock, tracking
```

On Windows, `run_tests.bat` picks the virtualenv interpreter automatically. The same
suite runs in CI on every push (`.github/workflows/tests.yml`).

## Architecture

A three-tier client–server application, with an MVC variant at the application tier:

| Tier / module | File | Responsibility |
|---|---|---|
| Presentation | `templates/index.html` | three portals, forms, rendering; issues HTTP calls only, never SQL |
| Controller | `app.py` | 15 Flask routes: validation, status codes, response assembly |
| Domain rules | `services.py` | lifecycle stages, transition metadata, contact masking |
| Data access | `db.py` | connection, schema, seeding, row mapping, batched queries |
| Cross-cutting | `security.py` | `@require_roles` decorator |

Data model: `users`, `drivers`, `shipments`, `tracking_history` (foreign keys enforced,
`ON DELETE CASCADE` on the audit log).

## Repository layout

```
app.py               Flask routes
db.py                SQLite schema, seeding, row mapping
services.py          lifecycle rules and helpers
security.py          RBAC decorator
templates/           single-page front end
tests/               pytest suite (35 cases)
scripts/             smoke test, latency benchmark, usability audit
docs/evidence/       test logs, benchmark output, usability audit
docs/prototype/      archived v1 browser prototype (pre-Git)
```

## Evidence

`docs/evidence/` keeps the verification artefacts behind the reported results:

- `pytest-red-before-fix.txt` — the defects failing before they were fixed
- `pytest-final.txt`, `junit-final.xml` — the passing run
- `smoke-test.txt` — end-to-end system checks
- `nfr-01-latency.txt` — latency before/after removing an N+1 query
- `nfr-03-usability.txt` — static usability proxies

## Known limitations

- the presentation layer is a single 2,209-line file; splitting it is planned for v2.0
- no browser automation: the UI is checked manually, the API is covered by tests
- no CSRF token or login rate limiting (session cookies are `HttpOnly`, all SQL is parameterised)
- admin tables use 12 px text, below the 14 px body-text guideline used in the report
- an intermediate prototype build was overwritten before version control was adopted;
  only v1 and the integrated build are preserved

## Course

COMP 3500SEF Software Engineering (Autumn 2026) — group project.
Report, presentation recording and individual logbooks are submitted separately.
