# Tables for the report

Paste these into the PDF after the corresponding section. They carry the detail that the
1000-word body cannot.

## Table 1 — Requirement traceability

| ID | Requirement | Design element | Implementation | Test |
|---|---|---|---|---|
| FR-01 | Shipment CRUD with field and weight validation | Fig. 2, Fig. 7 | `app.py` create / update / delete routes | `tests/test_shipments.py` |
| FR-02 | Assign a courier only within vehicle capacity | Fig. 3 guard | `api_assign_driver` | `tests/test_assign.py` |
| FR-03 | Dashboard data per lifecycle stage | Fig. 1 | `api_get_shipments` | `tests/test_coverage.py` |
| FR-04 | A driver sees only their own shipments | Fig. 2 | driver filter in `api_get_shipments` | `test_coverage.py::test_driver_only_sees_own_shipments` |
| FR-05 | Strictly sequential five-stage lifecycle | Fig. 3 | `LIFECYCLE_STAGES`, `api_advance_stage` | `tests/test_lifecycle.py` |
| FR-06 | Archiving at delivery locks the record | Fig. 3 note | HTTP 409 in update / delete | `tests/test_shipments.py` (2 cases) |
| FR-07 | Public tracking with checkpoint timeline | Fig. 5 | `api_public_track` | `tests/test_tracking.py` |
| FR-08 | Unknown identifier returns 404 without data | Fig. 5 alt | `api_public_track` | `tests/test_tracking.py` (2 cases) |
| FR-09 | Login, logout and session handling | Fig. 2 | `api_login`, `api_logout`, `api_me` | `tests/test_auth.py` (6 cases) |
| FR-10 | Role separation with 401 / 403 | Fig. 1 | `security.require_roles` | `tests/test_auth.py`, `tests/test_lifecycle.py` |
| FR-11 | Database export and reset | Fig. 2 | `api_export_db`, `api_reset_db` | `tests/test_coverage.py` (2 cases) |
| FR-12 | Search and filter the shipment list | Fig. 2 | `templates/index.html` | manual walkthrough |

## Table 2 — Test results

| Level | Tool | Cases | Result |
|---|---|---|---|
| Unit and API | pytest, temporary database | 35 | 35 passed |
| System | `scripts/smoke_test.ps1` against the running server | 10 | 10 passed |
| Defects found by the suite | — | 5 | 5 fixed (`aab455c`) |
| Regression after the module split | pytest | 35 | 35 passed |
| Continuous integration | `.github/workflows/tests.yml` | every push | green |
| Latency at 10,000 shipments | `scripts/benchmark.py` | 6 samples | p95 138 ms |

## Table 3 — Response to the milestone review

| Finding from the review | Action taken | Evidence |
|---|---|---|
| No requirement identification, not traceable | requirements numbered, traceability matrix built | Table 1 |
| Functional and non-functional requirements mixed | state guards reclassified as FR-05 / FR-10; MVC moved to a design constraint | Section 2 |
| System boundary unclear | warehouse actor and inventory use cases removed | Fig. 2 |
| Design inconsistent with the requirements | client–server rework, diagrams redrawn against the code | Section 6, `docs/prototype/` |
| Too few test cases | 35 automated cases plus 10 system checks, boundary values included | Table 2 |
| Diagrams hard to read | one figure per slide, labels at 14 pt or larger | presentation |

## Table 4 — Non-functional requirements and measurements

| NFR | Target | Measured | Evidence |
|---|---|---|---|
| NFR-01 Latency | p95 ≤ 500 ms at 10,000 shipments | 138 ms | `docs/evidence/nfr-01-latency.txt` |
| NFR-02 Security | hashed passwords, parameterised SQL, debug off by default | all three present | code review, README |
| NFR-03 Usability | ≤ 5 interactions per task | 4 (driver advance) | `docs/evidence/nfr-03-usability.txt` |
| NFR-04 Privacy | contact data masked on the public API | masked | `tests/test_tracking.py` |
| NFR-05 Maintainability | one responsibility per module, files ≤ 400 lines | 398 / 355 / 50 / 24 lines | repository |
| NFR-06 Portability | ≤ 5 set-up steps on a clean machine | 3 commands after cloning (5 steps incl. activation) | README quick start |
