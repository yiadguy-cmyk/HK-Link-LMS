# Archived Builds

This folder keeps the earlier builds of the HK-Link LMS so that the architectural
change described in the project report can be inspected rather than taken on trust.

| Version | Date | Form | Persistence | Auth | Status |
|---|---|---|---|---|---|
| v1 | 26 Oct 2026 | Single-file browser prototype (`v1-localstorage-20261026.html`) | `localStorage` JSON store | none | Superseded |
| v2 | integrated build, current | Flask + SQLite (`app.py`, `templates/index.html`) | SQLite, 4 tables, FK enforced | session cookie + RBAC | Current |

## Notes

- v1 predates the adoption of Git. It is included here as-is, unmodified, so that
  the "before" state can be compared with the current build.
- An intermediate build (persistence added, still client-side) was overwritten before
  version control was adopted and is **not** preserved. This is one of the reasons the
  team moved to Git at the integration stage (first commit 27 Nov 2026).
- v1 is reference material only: it is not run by the integrated build and is not part
  of the delivered application.
