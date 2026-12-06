"""Command line: can-we-deliver demo."""

from __future__ import annotations

import argparse
import json
import tomllib
from datetime import date
from importlib import resources

from can_we_deliver import __version__
from can_we_deliver.fit import Fit, assess, from_notice, keyword_rank, load_profile, rank

TODAY = date(2027, 1, 10)
WORDS = ["machined", "aluminum", "brackets"]


def render(fits: list[Fit]) -> str:
    lines = []
    for i, f in enumerate(fits, 1):
        o = f.opportunity
        if f.margin is not None:
            head = f"{'left after full cost':<22}${f.margin:>9,.0f}"
        else:
            head = f"{'deliverable, cost open' if f.deliverable else 'cannot deliver':<32}"
        lines.append(f"{i}. {o.notice_id:<11}{head}  {o.title[:44]}")
        lines += [f"      - {r}" for r in f.reasons]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="can-we-deliver")
    parser.add_argument("--version", action="version", version=f"can-we-deliver {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="rank SYNTHETIC notices for a SYNTHETIC 20-person machine shop")
    parser.parse_args(argv)
    base = resources.files("can_we_deliver").joinpath("examples")
    with resources.as_file(base) as folder:
        profile = load_profile(folder / "model_profile.toml")
        notices = json.loads((folder / "model_notices.json").read_text())
        estimates = tomllib.loads((folder / "model_estimates.toml").read_text())
    opps = [from_notice(n, estimates["notice"].get(n["noticeId"])) for n in notices]
    unit = {k: v.get("unit_cost") for k, v in estimates["notice"].items()}
    print(f"SYNTHETIC data: invented notices and an invented firm; today = {TODAY}.")
    print(f"\nKeyword order for {', '.join(WORDS)}:")
    for i, o in enumerate(keyword_rank(opps, WORDS), 1):
        print(f"{i}. {o.notice_id:<11}{o.title[:60]}")
    fits = rank([assess(o, profile, unit.get(o.notice_id), TODAY) for o in opps])
    print("\nOrder by ability to deliver, then by what is left after full cost:")
    print(render(fits))
    print(
        f"\n{sum(f.deliverable for f in fits)} of {len(fits)} notices are deliverable "
        "for this firm."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
