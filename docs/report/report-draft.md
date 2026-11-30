# HK-Link Logistics Management System

https://github.com/yiadguy-cmyk/HK-Link-LMS

COMP 3500SEF Software Engineering — group project report
Group L02 · [member names] · December 2026

## 1. Introduction and scope

HK-Link LMS is a parcel tracking and dispatch system for a small Hong Kong courier. It
serves three roles: an administrator managing shipments and assigning couriers, a driver
advancing the stage of their own parcels, and a customer tracking a parcel without signing
in. Parcels follow a fixed five-stage lifecycle — *Order Created → Picked Up → Sorting Hub →
Out for Delivery → Delivered* — and every transition is written to an audit log. This
iteration covers shipment management, dispatch, public tracking and the audit trail;
warehouse inventory, payment and live GPS tracking are out of scope.

The group followed an **incremental process with plan-driven milestones**: a working
prototype was delivered, reviewed at a milestone gate, and the architecture was reworked in
response. Progress was reviewed in weekly meetings and recorded in individual logbooks.

## 2. Requirements engineering

The milestone review found our first requirement list untraceable and mixing functional
with non-functional statements, so the specification was rewritten. It now holds twelve
functional requirements (FR-01–FR-12) and six non-functional ones (NFR-01–NFR-06). Each
functional requirement is testable and mapped to a design element, a code location and at
least one test in **Table 1**.

Two examples show the precision aimed for. FR-05 fixes the lifecycle as a strictly
sequential state machine and forbids advancing a delivered parcel; FR-06 states that
reaching *Delivered* archives the proof of delivery and locks the record, giving the suite a
verifiable post-condition (HTTP 409 on update or delete). The non-functional requirements
are measurable rather than aspirational: latency, data exposure, maintainability and
portability each have a target and a measurement in **Table 4**.

## 3. System modelling and design

The design is a three-tier client–server application (Fig. 1): a single-page presentation
tier that issues JSON requests and contains no SQL, a Flask application tier, and a SQLite
data tier with four normalised tables and enforced foreign keys. Inside the application
tier we apply an **MVC variant**: routes act as controllers, the schema with row mapping and
lifecycle rules acts as the model, and the template with client renderers acts as the view.
We avoid claiming classical MVC because no object-relational model is used.

Modelling moved from boundary to objects. The use case diagram (Fig. 2) fixes the three
actors and their goals; the class model (Fig. 6) records the four entities behind the
tables; the activity diagram (Fig. 7) shows the create-order flow and its validation
branches. The central artefact is the lifecycle state machine (Fig. 3): its guard on the
first transition, and its terminal state, are implemented once in a single data structure,
so the rule cannot drift between the admin and driver interfaces. Two sequence diagrams
(Fig. 4, Fig. 5) record status advance and public tracking with their alternative paths —
403 for another driver's parcel, 400 for an illegal transition, 404 for an unknown id.

Two decisions shaped the build. A single-page client with a JSON API lets both workspaces
share one rendering pipeline, at the cost of a large client file (Section 7). Flask with
SQLite was preferred to Express/MongoDB because the data is strongly relational and one
process keeps deployment free of external services.

## 4. Implementation

The application tier is split into four modules with one responsibility each: `app.py`
(routes, validation, HTTP semantics), `services.py` (lifecycle constants, transition
metadata, masking), `db.py` (connection, schema, seeding, row mapping) and `security.py`
(the role decorator). The boundaries are verifiable by inspection: the routing module
contains no SQL and the data module imports no web framework.

Reuse appears at three levels: framework level (Flask routing and sessions, Werkzeug hashing,
SQLite foreign keys), component level (one `@require_roles` decorator on every privileged
route, one row-mapping function for list and detail views), and function level (shared
lifecycle constants). Security rests on parameterised SQL, PBKDF2 hashes, HTTP-only cookies,
masking on the public endpoint, and a debugger disabled unless an environment variable is set.

## 5. Testing

Testing runs at three levels. Unit and API tests use pytest against a temporary database so
the demo data is never touched: 35 cases cover authentication and role separation, shipment
CRUD with weight boundaries, lifecycle guards, assignment and capacity, public tracking, and
dashboard/export behaviour. Equivalence partitioning and boundary value analysis (0.1, 500,
500.01 kg) guided the negative cases; driver isolation is tested from two accounts. A system
script then checks ten end-to-end steps against the running server. Results are summarised in
**Table 2**.

The suite found five defects in our own code: delivered shipments could still be edited and
deleted, the weight lower bound accepted 0.05 kg, assignment ignored vehicle capacity, and
the public endpoint exposed full contact details. All five were fixed in commit `aab455c`;
the failing and passing runs are kept in `docs/evidence/`, and CI repeats the suite on every
push. The latency benchmark exposed an N+1 query that took 3.8 s at 10,000 shipments;
batching the history lookup reduced it to 138 ms. No user testing was performed.

## 6. Evolution

The system evolved through two versions. v1, delivered on 26 October, was one browser file
storing data in `localStorage` with no authentication. The milestone review classified the
boundary as unclear and the design as inconsistent, and produced an action list that drove
the rework (**Table 3**): remove the unimplemented warehouse subsystem, number every
requirement, redraw the diagrams against the code, and add automated tests. Persistence then
moved to the server, authentication and role checks moved into the server, and lifecycle rules
were centralised; the archived prototype in `docs/prototype/` makes the change inspectable.

The changes fall into the four maintenance categories: corrective (the five defects),
adaptive (template path, debug flag, portable run guide), perfective (splitting the monolith
under a green test suite) and preventive (tests, CI, ignore rules). Version control was
adopted at integration; later changes went through feature branches and pull requests. An
earlier prototype described itself as "Agile Scrum Iteration"; that is superseded — no
fixed-length sprints were run.

## 7. Reflection and limitations

Three lessons stand out. Requirements need identifiers from day one, or design and tests
cannot refer to them. Tests must exist before a refactor: the module split was safe only
because the suite already covered the behaviour. Version control cannot be retrofitted — one
intermediate build was lost, which is why the history starts at integration.

Main limitations: a single 2,209-line client file; no browser automation and no concurrency
testing; no CSRF token or login rate limiting; and small text in admin tables (67% of text
utilities below 14 px). Each is future work.

---

### Figures and tables

Fig. 1 Three-tier architecture · Fig. 2 Use cases · Fig. 3 Lifecycle state machine ·
Fig. 4 Sequence: status advance · Fig. 5 Sequence: public tracking · Fig. 6 Class model ·
Fig. 7 Activity: create order

Table 1 Requirement traceability · Table 2 Test results · Table 3 Response to the milestone
review · Table 4 Non-functional requirements and measurements
