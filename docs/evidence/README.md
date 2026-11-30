# Verification evidence

All logs below come from the same suite in `tests/`. The red run was recorded with the
31-case version; four cases covering FR-03 / FR-04 / FR-11 were added afterwards and
pass against the fixed code as well.

| File | Against | Result | What it shows |
|---|---|---|---|
| `pytest-red-before-fix.txt` | commit `8dd95ad` (before the fixes) | **5 failed, 26 passed** (31-case suite) | the defects were reproducible before being fixed |
| `pytest-final.txt` + `junit-final.xml` | current `main` (after fixes and refactor) | **35 passed** | every assertion passes on the delivered code |
| `smoke-test.txt` | running server (after the refactor) | **10/10 checks passed** | the system-level workflow works end to end |

## How the red log was produced

The assertions that guard the five fixes were written after the fixes existed, so
the "red" run was reconstructed in a throw-away worktree: the current test files
were executed against the pre-fix commit. Nothing was re-dated or edited; the
sequence can be reproduced with:

```bash
git worktree add .red-run 8dd95ad --detach
cp tests/*.py .red-run/tests/
cp pytest.ini .red-run/
cd .red-run && python -m pytest -p no:cacheprovider
```

The five failing assertions correspond to the defects fixed in `aab455c`:

| Test | Defect |
|---|---|
| `test_create_rejects_below_lower_boundary` | weight lower bound was `> 0` instead of `>= 0.1` |
| `test_delivered_shipment_is_locked_for_update` | delivered shipments could still be edited |
| `test_delivered_shipment_is_locked_for_delete` | delivered shipments could still be deleted |
| `test_assign_rejects_overweight_shipment` | assignment ignored the vehicle capacity |
| `test_public_payload_masks_contact_details` | public tracking exposed full contact details |

## Continuous integration

`.github/workflows/tests.yml` runs the same suite on every push to `main`; the
most recent run is visible under the repository's *Actions* tab.
