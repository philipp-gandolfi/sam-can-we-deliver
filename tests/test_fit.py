from datetime import date

import pytest

from can_we_deliver.cli import main
from can_we_deliver.fit import Opportunity, Profile, assess, from_notice, keyword_rank, rank

P = Profile(
    naics=["332710"],
    certifications=["SBA"],
    prep_days=10,
    proposal_cost_per_day=500.0,
    weekly_capacity=100,
    freight_per_shipment={"IL": 200.0},
    compliance_costs={"CMMC Level 2": 1000.0},
)
TODAY = date(2027, 1, 1)


def opp(**kw: object) -> Opportunity:
    base: dict[str, object] = dict(
        notice_id="N",
        title="t",
        notice_type="Solicitation",
        naics="332710",
        set_aside="",
        deadline=date(2027, 2, 1),
        state="IL",
        quantity=200,
        delivery_weeks=4,
        estimated_value=10000.0,
    )
    base.update(kw)
    return Opportunity(**base)  # type: ignore[arg-type]


def test_full_cost_adds_production_freight_proposal_and_compliance() -> None:
    f = assess(opp(requirements=("CMMC Level 2",)), P, 20.0, TODAY)
    assert f.deliverable and f.cost is not None
    assert f.cost.total == pytest.approx(200 * 20 + 200 + 10 * 500 + 1000)
    assert f.margin == pytest.approx(10000 - 10200)


@pytest.mark.parametrize(
    "change",
    [
        {"naics": "111111"},
        {"set_aside": "WOSB"},
        {"deadline": date(2027, 1, 5)},
        {"state": "TX"},
        {"quantity": 900},
        {"notice_type": "Sources Sought"},
        {"requirements": ("FedRAMP High",)},
    ],
)
def test_each_rule_makes_a_notice_undeliverable(change: dict[str, object]) -> None:
    assert not assess(opp(**change), P, 20.0, TODAY).deliverable


def test_rank_puts_deliverable_and_better_margin_first() -> None:
    fits = [
        assess(opp(notice_id="far", state="TX"), P, 20.0, TODAY),
        assess(opp(notice_id="thin"), P, 24.0, TODAY),
        assess(opp(notice_id="good"), P, 10.0, TODAY),
        assess(opp(notice_id="open"), P, None, TODAY),
    ]
    assert [f.opportunity.notice_id for f in rank(fits)] == ["good", "thin", "open", "far"]


def test_keyword_order_differs() -> None:
    a = opp(notice_id="a", title="machined aluminum brackets")
    b = opp(notice_id="b", title="turned pins")
    assert [o.notice_id for o in keyword_rank([b, a], ["machined", "brackets"])] == ["a", "b"]


def test_from_notice_reads_sam_field_names() -> None:
    o = from_notice(
        {
            "noticeId": "A",
            "naicsCode": "332710",
            "responseDeadLine": "2027-01-20T10:00:00-05:00",
            "placeOfPerformance": {"state": {"code": "IL"}},
            "type": "Solicitation",
        },
        {"quantity": 5},
    )
    assert o.deadline == date(2027, 1, 20) and o.state == "IL" and o.quantity == 5


def test_demo(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["demo"]) == 0
    out = capsys.readouterr().out
    assert (
        "Keyword order" in out
        and "3 of 5 notices are deliverable" in out
        and out.index("SYN-0003   left") < out.index("SYN-0001   cannot")
    )
