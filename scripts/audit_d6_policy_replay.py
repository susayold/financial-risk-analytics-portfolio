"""Read-only, aggregate reconciliation for the published D6 policy scenarios."""
from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "public" / "data"
D6 = ROOT / "block-d" / "D6_DECISION_POLICY"
POLICIES = ("GROWTH", "BALANCED", "CONSERVATIVE")
ROUTES = (("approved", "approval"), ("review", "review"), ("declined", "decline"))


def close(actual: Decimal, expected: Decimal, name: str, tolerance=Decimal("1e-12")):
    if not actual.is_finite() or not expected.is_finite() or abs(actual - expected) > tolerance:
        raise ValueError(f"{name} does not reconcile")


def by_policy(rows: list):
    indexed = {row["scenario"]: row for row in rows}
    if len(rows) != len(POLICIES) or set(indexed) != set(POLICIES):
        raise ValueError("Expected one row per policy")
    return indexed


def audit_row(source, selected, public, cohort_rows, cohort_bad):
    label = source["scenario"]
    oot, validation = public["oot"], public["validation"]
    if selected["validation_basis"] != "Validation-2016" or validation["basis"] != selected["validation_basis"]:
        raise ValueError(f"{label} validation basis changed")
    if source["split"] != "historical OOT policy replay 2017" or oot["split"] != source["split"]:
        raise ValueError(f"{label} 2017 replay basis changed")
    cutoffs = [Decimal(source[key]) for key in ("approve_cutoff", "decline_cutoff")]
    if not 0 <= cutoffs[0] < cutoffs[1] <= 1:
        raise ValueError(f"{label} invalid cutoffs")
    for key, cutoff in zip(("approve_cutoff", "decline_cutoff"), cutoffs, strict=True):
        if not cutoff == Decimal(selected[key]) == validation[key]:
            raise ValueError(f"{label} {key} does not match frozen Validation-2016")

    routes = {}
    total_accounts = bad_accounts = 0
    total_ead = total_el = Decimal(0)
    for route, share in ROUTES:
        count = int(source[f"{route}_accounts"])
        if count <= 0 or count != oot[f"{route}_accounts"]:
            raise ValueError(f"{label} {route} count drift")
        recorded_share = Decimal(source[f"{share}_rate"])
        close(recorded_share, Decimal(count) / cohort_rows, f"{label} {route} share")
        close(oot[f"{share}_rate"], recorded_share, f"{label} public {route} share")

        bad_rate = Decimal(source[f"historical_{route}_bad_rate"])
        if not 0 <= bad_rate <= 1:
            raise ValueError(f"{label} {route} invalid bad rate")
        recovered_bad = round(bad_rate * count)
        close(bad_rate * count, Decimal(recovered_bad), f"{label} {route} integer bad count",
              Decimal("1e-8"))
        close(oot[f"{route}_bad_rate"], bad_rate, f"{label} public {route} bad rate")

        ead = Decimal(source[f"{route}_ead"])
        loss = Decimal(source[f"{route}_expected_loss_proxy"])
        if ead <= 0 or not 0 <= loss <= ead:
            raise ValueError(f"{label} {route} invalid EAD or loss")
        close(oot[f"{route}_ead"], ead, f"{label} public {route} EAD", Decimal("0.01"))
        close(oot[f"{route}_el_proxy"], loss, f"{label} public {route} loss", Decimal("0.01"))
        close(Decimal(source[f"{route}_el_rate"]), loss / ead, f"{label} {route} loss rate")
        close(oot[f"{route}_el_rate"], loss / ead, f"{label} public {route} loss rate")

        routes[route] = {"accounts": count, "historical_bad": recovered_bad}
        total_accounts += count
        bad_accounts += recovered_bad
        total_ead += ead
        total_el += loss

    if (total_accounts, bad_accounts) != (cohort_rows, cohort_bad):
        raise ValueError(f"{label} routes do not match the Page 03 OOT denominators")
    close(total_ead, Decimal(source["route_ead_total"]), f"{label} total EAD", Decimal("0.01"))
    close(total_el, Decimal(source["route_el_total"]), f"{label} total EL", Decimal("0.01"))
    close(Decimal(source["route_share_total"]), Decimal(1), f"{label} total share")

    not_auto_bad = cohort_bad - routes["approved"]["historical_bad"]
    good = cohort_rows - cohort_bad
    not_auto_good = good - (routes["approved"]["accounts"] - routes["approved"]["historical_bad"])
    for public_key, source_key, rebuilt in (
        ("bad_capture_rate", "historical_bad_capture_rate", Decimal(not_auto_bad) / cohort_bad),
        ("good_route_out_rate", "historical_good_route_out_rate", Decimal(not_auto_good) / good),
    ):
        reported = Decimal(source[source_key])
        close(reported, rebuilt, f"{label} {source_key}")
        close(oot[public_key], reported, f"{label} public {public_key}")
    return {
        "scenario": label,
        "approve_cutoff": str(cutoffs[0]),
        "decline_cutoff": str(cutoffs[1]),
        "routes": routes,
        "bad_not_auto_approved": not_auto_bad,
        "good_not_auto_approved": not_auto_good,
        "oot_ead_proxy": str(total_ead.quantize(Decimal("0.01"))),
        "oot_expected_loss_proxy": str(total_el.quantize(Decimal("0.01"))),
    }


def audit(page03, page04, selection, replay):
    oot = page03["oot"]
    n, bad = oot["rows"], oot["bad"]
    if not isinstance(n, int) or not isinstance(bad, int) or not 0 < bad < n:
        raise ValueError("Invalid Page 03 OOT denominators")
    matched = [x for x in page03["population"]["splits"] if x["split"] == "OOT 2017"]
    if len(matched) != 1 or (matched[0]["rows"], matched[0]["bad"]) != (n, bad):
        raise ValueError("Page 03 OOT denominators disagree across sections")
    chosen, released, browser = map(by_policy, (selection, replay, page04["policies"]))
    results = [audit_row(released[k], chosen[k], browser[k], n, bad) for k in POLICIES]
    for key in ("oot_ead_proxy", "oot_expected_loss_proxy"):
        if len({row[key] for row in results}) != 1:
            raise ValueError(f"{key} changes across routes on a common cohort")
    return {
        "population": "historical 2017 OOT accepted/booked accounts",
        "accounts": n,
        "observed_bad": bad,
        "observed_good": n - bad,
        "scenarios": results,
        "boundary": "Simulated routing only, not defaults prevented or realized losses saved.",
    }


def read_inputs():
    def page(name):
        return json.loads((PUBLIC / name).read_text(encoding="utf-8"), parse_float=Decimal)

    def csv_rows(name):
        with (D6 / name).open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    return (
        page("page-03-model-decisioning.json"),
        page("page-04-loss-policy-stress.json"),
        csv_rows("D6_POLICY_SCENARIOS.csv"),
        csv_rows("D6_OOT_POLICY_REPLAY.csv"),
    )


if __name__ == "__main__":
    print(json.dumps(audit(*read_inputs()), indent=2))
