# HK-Link Logistics Management System

https://github.com/yiadguy-cmyk/HK-Link-LMS

COMP 3500SEF Software Engineering — group project report
Group L02 · [member names] · December 2026

## 1. Introduction and scope

HK-Link LMS is a parcel tracking and dispatch system for a small Hong Kong courier.
It serves three roles: an administrator managing shipments and assigning couriers, a
driver advancing the stage of their own parcels, and a customer tracking a parcel without
signing in. Parcels follow a fixed five-stage lifecycle — *Order Created → Picked Up →
Sorting Hub → Out for Delivery → Delivered* — and every transition is written to an audit
log. This iteration covers shipment management, dispatch, public tracking and the audit
trail; warehouse inventory, payment and live GPS tracking are out of scope. The project
followed an incremental process with plan-driven milestones: a working prototype was
reviewed at a milestone gate, and the architecture was reworked in response.

## 2. Requirements engineering

Requirements were refined after the milestone review, which found our first list
untraceable and mixing functional with non-functional statements. The revised
specification has twelve functional requirements (FR-01–FR-12) and six non-functional
ones (NFR-01–NFR-06). Each functional requirement is testable and mapped to a design
element, a code location and at least one test (Table 1).

Two examples show the precision aimed for. FR-05 fixes the lifecycle as a
strictly sequential state machine and forbids advancing a delivered parcel. FR-06 states
that reaching *Delivered* archives the proof of delivery and locks the record, giving the
suite a verifiable post-condition: `PUT` or `DELETE` on a delivered shipment must return
409. The non-functional requirements are measurable rather than aspirational: NFR-01
targets p95 below 500 ms at 10,000 shipments, NFR-04 requires masking of personal data on
the public endpoint, and NFR-05 bounds files at 400 lines.

## 3. System modelling and design

The design is a three-tier client–server application (Fig. 1). The presentation tier is a
single-page client that issues JSON requests and contains no SQL; the application tier is
a Flask service; the data tier is SQLite with four normalised tables and enforced foreign
keys. Inside the application tier we apply an MVC variant: routes act as controllers, the
schema with row mapping and lifecycle rules acts as the model, and the template with
client renderers acts as the view. We avoid claiming classical MVC because no
object-relational model is used, and we state that limitation rather than hide it.

The central artefact is the lifecycle state machine (Fig. 3). Its guard on the first
transition — a parcel cannot be picked up before a driver is assigned — and its terminal
state are implemented once in a single data structure, so the rule cannot drift between
the admin and driver interfaces. Two sequence diagrams (Fig. 4, Fig. 5) record status
advance and public tracking with their alternative paths: 403 for another driver's
parcel, 400 for an illegal transition, 404 for an unknown id. One deliberate decision was
to keep a single-page client with a JSON API rather than server-rendered pages, so that
both workspaces share one rendering pipeline; the cost is a large client file (Section 7).

## 4. Implementation

The application tier is split into four modules with one responsibility each: `app.py`
(routes, validation, HTTP semantics), `services.py` (lifecycle constants, transition
metadata, masking), `db.py` (connection, schema, seeding, row mapping) and `security.py`
(the role decorator). The boundaries are verifiable: the routing module contains no SQL
and the data module imports no web framework.

Reuse appears at three levels. Framework level uses Flask routing and sessions, Werkzeug
password hashing and SQLite foreign keys. Component level uses one `@require_roles`
decorator on every privileged route and one row-mapping function for list and detail
views. Function level shares the lifecycle constants with both the admin and driver
paths. Security rests on parameterised SQL, PBKDF2 hashes, HTTP-only cookies, masking on
the public endpoint, and a debugger disabled unless an environment variable is set.

## 5. Testing

Testing runs at three levels. Unit and API tests use pytest against a temporary database:
35 cases cover authentication and role separation (8), shipment CRUD with weight
boundaries (10), lifecycle guards (6), assignment and capacity (3), public tracking (4)
and dashboard/export behaviour (4). A system script checks ten end-to-end steps against
the running server. Equivalence partitioning and boundary value analysis (0.1, 500,
500.01 kg) guided the negative cases, and driver isolation is tested from two accounts.

The suite found five defects in our own code: delivered shipments could still be edited
and deleted, the weight lower bound accepted 0.05 kg, assignment ignored vehicle
capacity, and the public endpoint exposed full contact details. All five were fixed in
commit `aab455c`; the failing and passing runs are kept in `docs/evidence/`, and CI
repeats the suite on every push. The NFR-01 benchmark exposed an N+1 query that took
3.8 s at 10,000 shipments; batching the history lookup reduced it to 138 ms.

## 6. Evolution

The system evolved through two versions. v1, delivered on 26 October, was one browser
file storing data in `localStorage` with no authentication. The milestone review called
the system boundary unclear and the design inconsistent, so persistence moved to the
server, authentication and role checks moved into the server, and lifecycle rules were
centralised. The archived prototype in `docs/prototype/` makes the change inspectable.

The changes fall into the four maintenance categories: corrective (the five defects),
adaptive (template path, debug flag, portable run guide), perfective (splitting the
monolith under test coverage) and preventive (test suite, CI, ignore rules). Version
control was adopted at integration; later changes went through feature branches and pull
requests. An earlier prototype described itself as "Agile Scrum Iteration"; that is
superseded — no fixed-length sprints were run.

## 7. Reflection and limitations

Three lessons stand out. Requirements need identifiers from day one, or design and tests
cannot refer to them. Tests must exist before a refactor, not after: the module split was
safe only because the suite already covered the behaviour. Version control cannot be
retrofitted — one intermediate build was lost, which is why the history starts at
integration.

Main limitations: a single 2,209-line client file, no browser automation (the interface
was checked manually while the API is covered by tests), no CSRF token or login rate
limiting, and small text in admin tables. Each is future work.

---

### Figures and tables

Fig. 1 Three-tier architecture · Fig. 2 Use cases · Fig. 3 Lifecycle state machine ·
Fig. 4 Sequence: status advance · Fig. 5 Sequence: public tracking · Fig. 6 Class model ·
Fig. 7 Activity: create order

Table 1 Requirement traceability (FR → design → code → test) · Table 2 Test results
