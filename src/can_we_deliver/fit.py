"""Rank contract notices by whether a firm can deliver and what full cost leaves, not by keyword.

Everything here runs offline on files you supply. There is no SAM.gov login, key or download:
`from_notice` reads the field names of SAM.gov's public notice format from a JSON file.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime
from math import ceil
from pathlib import Path
from typing import Any

INFO_ONLY = {"Sources Sought", "Special Notice", "Award Notice"}


@dataclass(frozen=True)
class Profile:
    naics: list[str]
    certifications: list[str]  # set-aside programs the firm qualifies for, e.g. "SBA"
    prep_days: int  # days the firm needs to prepare a compliant response
    proposal_cost_per_day: float  # cost of one day of proposal work
    weekly_capacity: int  # units the firm can make per week next to its other work
    freight_per_shipment: dict[str, float]  # by state; a state not listed is not served
    compliance_costs: dict[str, float] = field(default_factory=dict)  # requirement -> one-time cost


@dataclass(frozen=True)
class Opportunity:
    notice_id: str
    title: str
    notice_type: str
    naics: str
    set_aside: str
    deadline: date | None
    state: str
    quantity: int = 0
    delivery_weeks: int = 0
    estimated_value: float | None = None  # the buyer's published estimate, if any
    requirements: tuple[str, ...] = ()


@dataclass(frozen=True)
class Cost:
    production: float
    freight: float
    proposal: float
    compliance: float

    @property
    def total(self) -> float:
        return self.production + self.freight + self.proposal + self.compliance


@dataclass(frozen=True)
class Fit:
    opportunity: Opportunity
    deliverable: bool
    reasons: list[str]
    cost: Cost | None = None

    @property
    def margin(self) -> float | None:
        o = self.opportunity
        if self.cost is None or o.estimated_value is None:
            return None
        return o.estimated_value - self.cost.total


def from_notice(item: dict[str, Any], extra: dict[str, Any] | None = None) -> Opportunity:
    """Read SAM.gov notice field names; `extra` adds what a notice states in its attachments."""
    place = item.get("placeOfPerformance") or {}
    deadline = item.get("responseDeadLine")
    x = extra or {}
    return Opportunity(
        notice_id=str(item.get("noticeId", "")),
        title=str(item.get("title", "")),
        notice_type=str(item.get("type", "")),
        naics=str(item.get("naicsCode", "")),
        set_aside=str(item.get("typeOfSetAside") or ""),
        deadline=datetime.fromisoformat(deadline[:10]).date() if deadline else None,
        state=str(((place.get("state") or {}).get("code")) or ""),
        quantity=int(x.get("quantity", 0)),
        delivery_weeks=int(x.get("delivery_weeks", 0)),
        estimated_value=x.get("estimated_value"),
        requirements=tuple(x.get("requirements", ())),
    )


def assess(o: Opportunity, p: Profile, unit_cost: float | None, today: date) -> Fit:
    """Deliverability first; full cost only for notices the firm can deliver."""
    reasons: list[str] = []
    ok = True
    if o.naics not in p.naics:
        ok = False
        reasons.append(f"NAICS {o.naics} is outside the firm's codes")
    if o.set_aside and o.set_aside not in p.certifications:
        ok = False
        reasons.append(f"set aside for {o.set_aside}, which the firm does not hold")
    if o.deadline is not None and (o.deadline - today).days < p.prep_days:
        ok = False
        reasons.append(f"{(o.deadline - today).days} days to respond, the firm needs {p.prep_days}")
    if o.state not in p.freight_per_shipment:
        ok = False
        reasons.append(
            f"delivery to {o.state or 'an unstated place'}, which the firm does not serve"
        )
    if o.quantity and o.delivery_weeks:
        weeks_needed = ceil(o.quantity / p.weekly_capacity)
        if weeks_needed > o.delivery_weeks:
            ok = False
            reasons.append(
                f"{o.quantity} units need {weeks_needed} weeks, "
                f"the notice allows {o.delivery_weeks}"
            )
    if o.notice_type in INFO_ONLY:
        ok = False
        reasons.append(f"{o.notice_type}: answer it if useful, but no award comes from this notice")
    if not ok:
        return Fit(o, False, reasons)
    if unit_cost is None or not o.quantity:
        return Fit(o, True, reasons + ["full cost unknown: no unit cost estimate or quantity"])
    compliance = 0.0
    for req in o.requirements:
        if req not in p.compliance_costs:
            return Fit(o, False, reasons + [f"requires {req}, which the firm has no plan to meet"])
        compliance += p.compliance_costs[req]
    cost = Cost(
        production=o.quantity * unit_cost,
        freight=p.freight_per_shipment[o.state],
        proposal=p.prep_days * p.proposal_cost_per_day,
        compliance=compliance,
    )
    fit = Fit(o, True, reasons, cost)
    if fit.margin is None:
        fit.reasons.append(f"full cost ${cost.total:,.0f}; no published estimate to compare")
    else:
        fit.reasons.append(
            f"full cost ${cost.total:,.0f} against an estimate of ${o.estimated_value:,.0f}"
        )
    return fit


def rank(fits: list[Fit]) -> list[Fit]:
    """Deliverable first, then by what is left after full cost; unknown margins after known ones."""

    def key(f: Fit) -> tuple[bool, bool, float]:
        return (not f.deliverable, f.margin is None, -(f.margin or 0.0))

    return sorted(fits, key=key)


def keyword_rank(opps: list[Opportunity], words: list[str]) -> list[Opportunity]:
    """The order a keyword search gives: most matching words in the title first."""

    def hits(o: Opportunity) -> int:
        title = o.title.lower()
        return sum(w.lower() in title for w in words)

    return sorted(opps, key=lambda o: -hits(o))


def load_profile(path: Path) -> Profile:
    data: dict[str, Any] = tomllib.loads(path.read_text())
    return Profile(**data)
