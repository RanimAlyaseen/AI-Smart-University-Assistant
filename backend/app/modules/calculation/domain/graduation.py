# Ported verbatim from docs/architecture/reference_impl/sua_domain/graduation.py (architect's executable
# specification, golden tests in tests/unit). Only formatting was changed. Do not edit the rules
# here without changing the specification.
"""Graduation assessment - executable specification V0.2.2 (Blueprint 6.3, PA-04, PA-12, PA-17, PA-18).

Key rules
* A completed course (after equivalency mapping) is used for at most ONE course requirement (no double counting).
* Allocation is EXACT, not greedy: a bounded search finds an allocation that satisfies the largest number of
  course requirements (compulsory courses and elective groups). Overlapping elective groups are therefore handled
  correctly (PA-04 required case). PA-12: the eligibility graph is split into independent components; a component
  with one requirement, or where every course is eligible for only one requirement (e.g. ordinary compulsory
  courses), is resolved directly; the memoised search runs only inside components with genuine overlap. If one
  component exceeds the node budget, only ITS requirements become "unresolved" (allocation_search_limit) -
  never a false "outstanding".
* PA-18: one deterministic allocation WITNESS is computed (maximising first the requirements met if every unresolved
  course counted, then the requirements met by certain courses only). Requirement statuses and allocated_course_codes
  are both read from that witness, so they always agree; no course is allocated twice. Overall course outcome is
  exact: all satisfied <=> satisfiable with certain courses; some outstanding <=> not satisfiable even optimistically.
* PA-17: a course with credit "not_eligible" is CONFIRMED ineligible: it is excluded (in or outside the curriculum),
  never counted in unresolved_ects and never used for a requirement; its ECTS are reported as ineligible_ects.
* Equivalencies map to the canonical curriculum code; two student courses mapping to one canonical course earn
  credit once (duplicate_credit_ignored).
* Internship/capstone/practical/other requirements are satisfied only by completion records declared for the
  PINNED curriculum version; course attempts never satisfy them, and completion records never add ECTS.
  Records declared for another version are reported and ignored (never silently reused).
* Credit progress counts only certain credits; possibly-countable credits are reported separately.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

VERIFIED = "verified"


@dataclass(frozen=True)
class Requirement:
    code: str
    type: str  # compulsory_course | elective_group | internship | capstone | practical | other
    course_code: str | None = None
    group_courses: tuple[str, ...] = ()
    required_count: int | None = None
    required_ects: Decimal | None = None
    order: int = 100
    interpretation_status: str = VERIFIED


@dataclass(frozen=True)
class Curriculum:
    version_id: str
    courses: dict  # canonical code -> ects (Decimal)
    requirements: tuple[Requirement, ...]
    equivalencies: tuple[tuple[str, str, str], ...] = ()  # (from, to, status)
    required_total_ects: Decimal = Decimal(240)
    total_ects_status: str = VERIFIED


@dataclass(frozen=True)
class CourseOutcome:
    course_code: str
    completion: str  # completed | unresolved | not_completed
    ects: Decimal
    credit: str  # eligible | unresolved | not_eligible


@dataclass(frozen=True)
class CompletionRecord:
    requirement_code: str
    curriculum_version_id: str
    status: str  # incomplete | in_progress | completed | unresolved


@dataclass
class Unit:
    canonical: str
    ects: Decimal
    certain: bool
    source: str


@dataclass
class Assessment:
    status: str
    requirements: dict = field(default_factory=dict)  # code -> (status, reason)
    eligible_completed_ects: Decimal = Decimal(0)
    unresolved_ects: Decimal = Decimal(0)
    notes: list = field(default_factory=list)
    allocated_course_codes: dict = field(
        default_factory=dict
    )  # code -> student course codes (PA-18 witness)
    ineligible_ects: Decimal = Decimal(0)  # PA-17: confirmed not eligible


ALLOCATION_NODE_BUDGET = 200_000  # per component (configurable)


class AllocationLimit(Exception):
    pass


def _units(
    cur: Curriculum, outcomes: list[CourseOutcome], notes: list
) -> tuple[list[Unit], Decimal, Decimal]:
    """Returns (units, unmatched_possible_ects, ineligible_ects).
    PA-17: a course whose credit is CONFIRMED not eligible (credit == "not_eligible") is excluded completely, whatever
    its completion state and whether or not it is in the curriculum. It never becomes a unit, never adds to
    unresolved_ects and can never satisfy a credit-bearing requirement. Its ECTS are reported as ineligible."""
    eq = {}
    for f, t, st in cur.equivalencies:
        eq[f] = (t, st == VERIFIED)
    best: dict[str, Unit] = {}
    unmatched_possible = Decimal(0)
    ineligible = Decimal(0)
    for o in sorted(outcomes, key=lambda x: x.course_code):
        if o.completion == "not_completed":
            continue
        if o.credit == "not_eligible":  # PA-17: confirmed ineligible, not unresolved
            ineligible += o.ects
            notes.append(("credit_not_eligible_ignored", o.course_code))
            continue
        certain = o.completion == "completed" and o.credit == "eligible"
        if o.course_code in cur.courses:
            canon = o.course_code
        elif o.course_code in eq:
            canon, eq_ok = eq[o.course_code]
            certain = certain and eq_ok
            if not eq_ok:
                notes.append(("equivalency_not_verified", o.course_code))
        else:
            notes.append(("course_not_in_curriculum", o.course_code))
            unmatched_possible += o.ects  # may or may not count (free-elective rule unknown)
            continue
        u = Unit(canon, o.ects, certain, o.course_code)
        prev = best.get(canon)
        if prev is None:
            best[canon] = u
        else:
            keep, drop = (
                (prev, u)
                if (prev.certain, prev.source == canon) >= (u.certain, u.source == canon)
                else (u, prev)
            )
            best[canon] = keep
            notes.append(("duplicate_credit_ignored", drop.source))
    return sorted(best.values(), key=lambda u: u.canonical), unmatched_possible, ineligible


def _eligible(u: Unit, r: Requirement) -> bool:
    return (r.type == "compulsory_course" and u.canonical == r.course_code) or (
        r.type == "elective_group" and u.canonical in r.group_courses
    )


def _components(units: list[Unit], reqs: list[Requirement]):
    """PA-12: split the unit/requirement eligibility graph into connected components. Components never compete for
    a unit, so the optimum for the whole curriculum is the sum of the component optima (exactness is preserved)."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        parent[find(a)] = find(b)

    for i, u in enumerate(units):
        for j, r in enumerate(reqs):
            if _eligible(u, r):
                union(("u", i), ("r", j))
    for j in range(len(reqs)):
        find(("r", j))
    groups = {}
    for j in range(len(reqs)):
        groups.setdefault(find(("r", j)), ([], []))[1].append(j)
    for i, u in enumerate(units):
        if ("u", i) in parent and find(("u", i)) in groups:
            groups[find(("u", i))][0].append(i)
    return sorted(groups.values(), key=lambda g: min(g[1]))


# ---------------------------------------------------------------------------------------------------------------
# PA-18: allocation WITNESS. One allocation (unit -> at most one requirement) is computed and reported; requirement
# statuses are read from that same allocation, so allocated_course_codes always match the statuses.
#   need(r)      = 1 course (compulsory) | required_count courses | required_ects ECTS
#   satisfied    = the CERTAIN units assigned to r meet need(r)
#   unresolved   = all units assigned to r (certain + unresolved) meet need(r), but the certain ones do not
#   outstanding  = otherwise
# The allocation maximises, lexicographically, (O = number of requirements met by all assigned units,
#                                               P = number met by certain units only).
# This makes the overall course outcome exact:  P = N  <=>  some allocation meets everything with certain courses;
# some requirement outstanding  <=>  no allocation can meet everything even if every unresolved course counts.
# Which requirement is reported outstanding (or unresolved) when several are interchangeable depends on the chosen
# optimal allocation; the tie-break is deterministic (requirement order, then code; units by canonical code) and the
# response notes "alternative_allocations_possible" for that component.
# ---------------------------------------------------------------------------------------------------------------


def _need(r: Requirement):
    if r.type == "compulsory_course":
        return 1, "count"
    if r.required_count:
        return r.required_count, "count"
    return r.required_ects, "ects"


def _amount(u: Unit, kind: str):
    return 1 if kind == "count" else u.ects


def _status_of(r: Requirement, assigned: list[Unit]) -> str:
    n, kind = _need(r)
    cert = sum((_amount(u, kind) for u in assigned if u.certain), 0)
    tot = sum((_amount(u, kind) for u in assigned), 0)
    return "satisfied" if cert >= n else ("unresolved" if tot >= n else "outstanding")


def _single_requirement(r: Requirement, units: list[Unit]) -> list[Unit]:
    """Exact (O, P)-optimal witness for one requirement with its own eligible units: certain units first."""
    n, kind = _need(r)
    ordered = sorted(units, key=lambda u: (not u.certain, u.canonical))
    if (
        sum((_amount(u, kind) for u in units if u.certain), 0) >= n
        or sum((_amount(u, kind) for u in units), 0) >= n
    ):
        out, acc = [], 0
        for u in ordered:
            if acc >= n:
                break
            out.append(u)
            acc += _amount(u, kind)
        return out
    return ordered  # cannot be met: show the partial progress


def _solve_component(units: list[Unit], reqs: list[Requirement], budget: int):
    """Returns (assignment list aligned with units: requirement index or None, nodes used)."""
    elig = [[j for j, r in enumerate(reqs) if _eligible(u, r)] for u in units]
    # fast path (PA-12): no unit is eligible for two requirements -> each requirement is solved on its own
    if len(reqs) == 1 or all(len(e) == 1 for e in elig):
        assign = [None] * len(units)
        for j, r in enumerate(reqs):
            mine = [i for i in range(len(units)) if j in elig[i]]
            chosen = {id(u) for u in _single_requirement(r, [units[i] for i in mine])}
            for i in mine:
                if id(units[i]) in chosen:
                    assign[i] = j
        return assign, 1
    needs0 = tuple((_need(r)[0], _need(r)[0]) for r in reqs)  # (remaining total, remaining certain)
    kinds = [_need(r)[1] for r in reqs]
    order = sorted(
        range(len(units)), key=lambda i: (len(elig[i]), units[i].canonical)
    )  # most constrained first
    nodes = [0]
    memo = {}

    def score(needs):
        return (sum(1 for t, _ in needs if t <= 0), sum(1 for _, c in needs if c <= 0))

    def go(k, needs):
        nodes[0] += 1
        if nodes[0] > budget:
            raise AllocationLimit()
        if k == len(order):
            return score(needs), ()
        key = (k, needs)
        if key in memo:
            return memo[key]
        i = order[k]
        u = units[i]
        sc, path = go(k + 1, needs)
        best = (sc, (None,) + path)  # skip unit i
        for j in elig[i]:
            t, c = needs[j]
            if c <= 0 or (t <= 0 and not u.certain):
                continue  # the unit cannot improve r_j
            a = _amount(u, kinds[j])
            nn = list(needs)
            nn[j] = (t - a, c - a if u.certain else c)
            sc, path = go(k + 1, tuple(nn))
            if sc > best[0]:
                best = (sc, (j,) + path)  # strict: deterministic tie-break
        memo[key] = best
        return best

    _, path = go(0, needs0)
    assign = [None] * len(units)
    for k, j in zip(order, path):
        assign[k] = j
    return assign, nodes[0]


def _normalise(units, reqs, assign):
    """Make the witness minimal and readable without changing any status: a met requirement keeps only the units it
    needs (certain units first); released and unused units are then shown as partial progress on requirements that
    are still not met even optimistically. Asserts that no status changes (O and P are already maximal)."""
    before = [
        _status_of(r, [units[i] for i in range(len(units)) if assign[i] == j])
        for j, r in enumerate(reqs)
    ]
    for j, r in enumerate(reqs):
        mine = [i for i in range(len(units)) if assign[i] == j]
        if before[j] == "outstanding":
            continue
        keep = {id(u) for u in _single_requirement(r, [units[i] for i in mine])}
        for i in mine:
            if id(units[i]) not in keep:
                assign[i] = None
    for i in sorted(range(len(units)), key=lambda i: units[i].canonical):
        if assign[i] is not None:
            continue
        for j in sorted(range(len(reqs)), key=lambda j: (reqs[j].order, reqs[j].code)):
            if before[j] == "outstanding" and _eligible(units[i], reqs[j]):
                assign[i] = j
                break
    after = [
        _status_of(r, [units[i] for i in range(len(units)) if assign[i] == j])
        for j, r in enumerate(reqs)
    ]
    assert after == before, "witness normalisation changed a status"
    return assign


def _allocate_witness(
    units: list[Unit], reqs: list[Requirement], budget: int | None = None, stats: dict | None = None
):
    """PA-18: returns {requirement code: (status, reason, [allocated student course codes])} for course requirements.
    No unit is ever allocated twice. A component over the node budget gets ("unresolved", "allocation_search_limit", [])
    for each of its requirements, and its units are not allocated; every other component stays exact."""
    budget = ALLOCATION_NODE_BUDGET if budget is None else budget
    result, total_nodes = {}, 0
    comps = _components(units, reqs)
    for ui, rj in comps:
        cu = [units[i] for i in ui]
        cr = [reqs[j] for j in rj]
        try:
            assign, n = _solve_component(cu, cr, budget)
            total_nodes += n
        except AllocationLimit:
            total_nodes += budget
            for r in cr:
                result[r.code] = ("unresolved", "allocation_search_limit", [])
            continue
        assign = _normalise(cu, cr, assign)
        shared = any(sum(1 for r in cr if _eligible(u, r)) > 1 for u in cu)
        for j, r in enumerate(cr):
            got = sorted(
                (cu[i] for i in range(len(cu)) if assign[i] == j), key=lambda u: u.canonical
            )
            st = _status_of(r, got)
            # one reason code per requirement (OpenAPI RequirementResult.reason): an outstanding requirement in a
            # component with shared courses is outstanding in THIS optimal allocation; another equally large
            # allocation could leave a different group outstanding (the overall outcome is the same).
            why = (
                "depends_on_unresolved_course"
                if st == "unresolved"
                else "alternative_allocations_possible"
                if (st == "outstanding" and shared)
                else None
            )
            result[r.code] = (st, why, [u.source for u in got])
    used = [s for v in result.values() for s in v[2]]
    assert len(used) == len(set(used)), "a course was allocated twice"
    if stats is not None:
        stats["nodes"] = stats.get("nodes", 0) + total_nodes
        stats["components"] = stats.get("components", 0) + len(comps)
    return result


def _allocate(
    units: list[Unit], reqs: list[Requirement], budget: int | None = None, stats: dict | None = None
):
    """Compatibility wrapper (PA-12 tests): (codes that can be met by the given units, codes over the budget)."""
    w = _allocate_witness(units, reqs, budget, stats)
    met = {
        c
        for c, (st, why, _) in w.items()
        if st != "outstanding" and why != "allocation_search_limit"
    }
    limited = {c for c, (_, why, _) in w.items() if why == "allocation_search_limit"}
    return met, limited


def assess(
    cur: Curriculum,
    outcomes: list[CourseOutcome],
    completions: list[CompletionRecord],
    gpa_check: str,
    stats: dict | None = None,
) -> Assessment:
    """gpa_check: result of gpa.meets_minimum() (satisfied | outstanding | unresolved)."""
    a = Assessment("unresolved")
    units, unmatched_possible, ineligible = _units(cur, outcomes, a.notes)
    course_reqs = sorted(
        [r for r in cur.requirements if r.type in ("compulsory_course", "elective_group")],
        key=lambda r: (r.order, r.code),
    )
    for code, (st, why, codes) in _allocate_witness(units, course_reqs, stats=stats).items():
        a.requirements[code] = (st, why)
        a.allocated_course_codes[code] = codes
    # non-course requirements (completion records for the pinned version only)
    recs = {}
    for c in completions:
        if c.curriculum_version_id != cur.version_id:
            a.notes.append(
                ("completion_record_for_other_curriculum_version_ignored", c.requirement_code)
            )
            continue
        recs[c.requirement_code] = c
    for r in cur.requirements:
        if r.type in ("compulsory_course", "elective_group"):
            continue
        c = recs.get(r.code)
        st = (
            {"completed": "satisfied", "unresolved": "unresolved"}.get(c.status, "outstanding")
            if c
            else "outstanding"
        )
        a.requirements[r.code] = (st, None)
    # interpretation status of the requirement itself caps the result
    for r in cur.requirements:
        st, why = a.requirements[r.code]
        if r.interpretation_status != VERIFIED and st == "satisfied":
            a.requirements[r.code] = ("unresolved", "requirement_not_verified")
    # credits
    a.eligible_completed_ects = sum((u.ects for u in units if u.certain), Decimal(0))
    a.unresolved_ects = (
        sum((u.ects for u in units if not u.certain), Decimal(0)) + unmatched_possible
    )
    a.ineligible_ects = ineligible  # PA-17: reported separately, never in unresolved_ects
    req = cur.required_total_ects
    if a.eligible_completed_ects >= req:
        tot = "satisfied"
    elif a.eligible_completed_ects + a.unresolved_ects >= req:
        tot = "unresolved"
    else:
        tot = "outstanding"
    if cur.total_ects_status != VERIFIED and tot == "satisfied":
        tot = "unresolved"
    a.requirements["TOTAL_ECTS"] = (tot, None)
    a.requirements["MIN_GPA"] = (
        gpa_check,
        None if gpa_check != "unresolved" else "complete_gpa_required",
    )
    sts = [s for s, _ in a.requirements.values()]
    # Blueprint 6.3 step 10 (unchanged from V0.1): any unresolved -> unresolved; else any outstanding -> outstanding.
    a.status = (
        "unresolved"
        if "unresolved" in sts
        else ("outstanding" if "outstanding" in sts else "estimated_satisfied")
    )
    return a
