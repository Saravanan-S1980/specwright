"""Test helper (Session 33): give a feature an ACCEPTED spec without a model, so a test of the PRD can get past its gate.

The PRD refuses until every accepted feature has an accepted spec (ADR 0047). Most PRD tests aren't about specs, so they call
`accept_spec` right after they accept a feature. It saves the same complete spec tests/test_specify.py builds, confirms every
proposal one at a time, and accepts it, all through the real store.
"""

from app.agents.citation_checker import CitationReport
from app.specs import SpecStore
from app.stages import specify as sp
from tests.test_specify import make_draft


def accept_spec(store: SpecStore, project_id: str, feature, *, by: str = "test") -> int:
    """Save a complete spec for `feature` (a stages.define.Feature), review every proposal, accept it. Returns the version."""
    spec = sp.assemble(make_draft(), feature, prompt="specify_v3", model="test")
    record = store.save(project_id, spec, sp.run_code_checks(spec, feature, {}, None)[:1] + [sp.check_basis(spec, feature), sp.check_flowchart(spec),
                        sp.check_criteria(spec, feature)], CitationReport())
    for line in record.lines:
        if line.status == "pending":
            store.review(project_id, feature.id, record.version, line.ref, "confirm", by=by)
    return store.accept(project_id, feature.id, record.version, by).version
