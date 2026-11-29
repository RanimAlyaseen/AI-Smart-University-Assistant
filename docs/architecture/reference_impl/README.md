# Executable reference specifications (V0.2)

These modules are **executable specifications** of the L3 domain engines, written by the architect to remove ambiguity
from Blueprint Section 6. They are **not application code**: no API, no database, no packaging. Developers may port or
copy them into `backend/app/modules/*/domain/`, keeping the tests as golden tests.

* `sua_domain/gpa.py` - GPA engine with per-fact verification statuses (PA-03)
* `sua_domain/graduation.py` - graduation assessment with bounded exact allocation (PA-04)
* `sua_domain/planner.py` - deterministic planner allocation and placement (PA-05)
* `tests/` - golden and edge-case tests (pytest)

Run: `python -m pytest -q tests` (Python 3.12+, only the standard library and pytest).
All data in the tests is synthetic. Grade coefficients follow BA V1.1 Section 38.1 and remain provisional until verified.
