"""Reconcile D6 aggregates and make common public-data drift visible."""
import copy
import re
from decimal import Decimal
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

from scripts.audit_d6_policy_replay import audit, read_inputs


class PolicyReplayAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = read_inputs()

    def test_frozen_integer_denominators(self):
        result = audit(*self.inputs)
        self.assertEqual((result["accounts"], result["observed_bad"], result["observed_good"]),
                         (44221, 5892, 38329))
        self.assertEqual([p["bad_not_auto_approved"] for p in result["scenarios"]],
                         [3938, 5348, 5848])
        balanced = result["scenarios"][1]
        self.assertEqual(balanced["routes"]["review"]["historical_bad"], 266)
        self.assertEqual(balanced["routes"]["declined"]["historical_bad"], 5082)
        self.assertEqual(balanced["oot_expected_loss_proxy"], "73649604.46")

    def test_reader_block_d_evidence_route_links_to_public_aggregates(self):
        root = Path(__file__).resolve().parents[1]

        class LinkParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.hrefs = set()

            def handle_starttag(self, tag, attrs):
                if tag == "a":
                    self.hrefs.add(dict(attrs).get("href"))

        page = root / "evidence" / "index.html"
        text = page.read_text(encoding="utf-8")
        links = LinkParser()
        links.feed(text)
        for target in (
            "block-d/D6_DECISION_POLICY/D6_POLICY_SCENARIOS.csv",
            "block-d/D6_DECISION_POLICY/D6_OOT_POLICY_REPLAY.csv",
            "public/data/page-03-model-decisioning.json",
            "public/data/page-04-loss-policy-stress.json",
        ):
            self.assertIn("../" + target, links.hrefs)
            self.assertTrue((root / target).is_file())
        self.assertIn("https://github.com/susayold/financial-risk-analytics-portfolio/tree/main/block-d", links.hrefs)
        self.assertNotIn('http-equiv="refresh"', text)
        self.assertIn("neither proves a default was prevented", text)
        self.assertIn("loss avoided", text)

    def test_reader_exposure_caveat_matches_historical_denominators(self):
        _, page04, _, replay = self.inputs
        row = next(row for row in replay if row["scenario"] == "BALANCED")
        chart_data = next(row["oot"] for row in page04["policies"] if row["scenario"] == "BALANCED")
        routes = ("approved", "review", "declined")
        for route in routes:
            for measure in ("accounts", "ead"):
                key = f"{route}_{measure}"
                self.assertEqual(Decimal(row[key]), chart_data[key])
        accounts = sum(Decimal(row[f"{route}_accounts"]) for route in routes)
        ead = sum(Decimal(row[f"{route}_ead"]) for route in routes)
        self.assertEqual(accounts, 44221)
        self.assertEqual(ead, Decimal(row["route_ead_total"]))
        account_share = Decimal(row["approved_accounts"]) / accounts
        ead_share = Decimal(row["approved_ead"]) / ead
        self.assertNotEqual(f"{account_share:.2%}", f"{ead_share:.2%}")

        evidence = Path(__file__).resolve().parents[1] / "evidence" / "index.html"
        text = evidence.read_text(encoding="utf-8")
        caveat = next(line for line in text.splitlines() if 'id="exposure-chart-limitation"' in line)
        self.assertIn("2017 historical simulation", caveat)
        self.assertIn("Exposure toggle shows dollar amounts", caveat)
        self.assertIn("bar widths and percentage labels still show shares of accounts", caveat)
        self.assertIn(f"{account_share:.2%} by account count", caveat)
        self.assertIn(f"{ead_share:.2%} by EAD", caveat)
        self.assertIn('href="../block-d/D6_DECISION_POLICY/D6_OOT_POLICY_REPLAY.csv"', caveat)

    def test_reader_approval_table_matches_frozen_account_and_ead_aggregates(self):
        _, _, _, replay = self.inputs
        evidence = Path(__file__).resolve().parents[1] / "evidence" / "index.html"
        source = evidence.read_text(encoding="utf-8")
        match = re.search(r'<table id="d6-approval-shares"[^>]*>.*?</table>', source, re.DOTALL)
        self.assertIsNotNone(match, "Missing static approval evidence table")
        table = ElementTree.fromstring(match.group())
        self.assertIn("2017 historical simulation", table.findtext("caption"))
        headers = table.findall("thead/tr/th")
        self.assertEqual([header.attrib["scope"] for header in headers], ["col"] * 3)
        self.assertEqual([header.text for header in headers],
                         ["Scenario", "Share of accounts", "Share of EAD proxy (USD)"])
        rows = table.findall("tbody/tr")
        self.assertEqual(len(rows), 3)
        routes = ("approved", "review", "declined")
        for visible, published in zip(rows, replay, strict=True):
            with self.subTest(scenario=published["scenario"]):
                self.assertEqual(visible.find("th").attrib["scope"], "row")
                self.assertEqual(visible.findtext("th"), published["scenario"].title())
                account_total = sum(Decimal(published[f"{route}_accounts"]) for route in routes)
                ead_total = sum(Decimal(published[f"{route}_ead"]) for route in routes)
                self.assertEqual(account_total, 44221)
                self.assertEqual(ead_total, Decimal(published["route_ead_total"]))
                self.assertEqual(ead_total, 614180275)
                cells = visible.findall("td")
                self.assertEqual(len(cells), 2)
                for cell, numerator, denominator, unit in (
                    (cells[0], Decimal(published["approved_accounts"]), account_total, ""),
                    (cells[1], Decimal(published["approved_ead"]), ead_total, "$"),
                ):
                    self.assertEqual(cell.findtext("strong"), f"{numerator / denominator:.2%}")
                    self.assertEqual([part.text for part in cell.findall("span/span")],
                                     [f"{unit}{numerator:,.0f} /", f"{unit}{denominator:,.0f}"])

    def test_review_and_decline_evidence_completes_both_route_partitions(self):
        _, _, _, replay = self.inputs
        evidence = Path(__file__).resolve().parents[1] / "evidence" / "index.html"
        source = evidence.read_text(encoding="utf-8")
        disclosure = re.search(r'<details id="d6-other-routes"[^>]*>.*?</details>', source, re.DOTALL)
        self.assertIsNotNone(disclosure, "Missing review and decline evidence")
        section = ElementTree.fromstring(disclosure.group())
        self.assertEqual(section.findtext("summary"), "Show manual review and decline")
        self.assertNotIn("open", section.attrib)
        table = section.find("table")
        self.assertEqual(table.get("id"), "d6-other-route-shares")
        self.assertIn("2017 historical simulation", table.findtext("caption"))
        column_headers = table.findall("thead/tr/th")
        self.assertEqual([(th.attrib["scope"], th.text) for th in column_headers], [
            ("col", "Scenario and route"), ("col", "Share of accounts"),
            ("col", "Share of EAD proxy (USD)"),
        ])
        supplement = table.findall("tbody/tr")
        self.assertEqual(len(supplement), 6)
        approved = re.search(r'<table id="d6-approval-shares"[^>]*>.*?</table>', source, re.DOTALL)
        original_rows = ElementTree.fromstring(approved.group()).findall("tbody/tr")
        self.assertEqual(len(original_rows), 3)
        for i, published in enumerate(replay):
            with self.subTest(scenario=published["scenario"]):
                visible = [original_rows[i], *supplement[2*i:2*i+2]]
                totals = [Decimal(44221), Decimal(614180275)]
                summed = [Decimal(0), Decimal(0)]
                for row, route, label in zip(
                    visible, ("approved", "review", "declined"),
                    (None, "Manual review", "Decline"), strict=True,
                ):
                    th = row.find("th")
                    self.assertEqual(th.get("scope"), "row")
                    if label:
                        self.assertEqual([part.text for part in th.findall("span")],
                                         [published["scenario"].title(), label])
                    else:
                        self.assertEqual(th.text, published["scenario"].title())
                    cells = row.findall("td")
                    self.assertEqual(len(cells), 2)
                    for j, (cell, measure, unit) in enumerate(zip(
                        cells, ("accounts", "ead"), ("", "$"), strict=True,
                    )):
                        numerator = Decimal(published[f"{route}_{measure}"])
                        amounts = [part.text for part in cell.findall("span/span")]
                        self.assertEqual(amounts, [f"{unit}{numerator:,.0f} /", f"{unit}{totals[j]:,.0f}"])
                        # Sum the literals a reviewer reads, not rounded percentages.
                        summed[j] += Decimal(amounts[0].strip(" /").removeprefix(unit).replace(",", ""))
                        self.assertEqual(cell.findtext("strong"), f"{numerator / totals[j]:.2%}")
                self.assertEqual(summed, totals)
                self.assertEqual(summed[1], Decimal(published["route_ead_total"]))

    def test_bad_capture_drift_is_rejected(self):
        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        p4["policies"][1]["oot"]["bad_capture_rate"] = Decimal("0.908")
        with self.assertRaisesRegex(ValueError, "public bad_capture_rate"):
            audit(p3, p4, selection, replay)

    def test_cutoff_or_amount_drift_is_rejected(self):
        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        replay[1]["approve_cutoff"] = "0.086"
        with self.assertRaisesRegex(ValueError, "frozen Validation-2016"):
            audit(p3, p4, selection, replay)

        p3, p4, selection, replay = copy.deepcopy(self.inputs)
        replay[1]["route_el_total"] = "73649600"
        with self.assertRaisesRegex(ValueError, "total EL"):
            audit(p3, p4, selection, replay)


if __name__ == "__main__":
    unittest.main()
