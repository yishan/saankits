"""Replay the fictional expense fixture to check the reviewer's evidence.

This is a source check, not a grader for generated answers. No live system is used.
"""
import runpy
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock


FIXTURE = Path(__file__).resolve().parents[2] / "saan-xray/fixtures/expense-claim"


class EmployeePage(HTMLParser):
    def __init__(self):
        super().__init__()
        self.options = {}
        self.option = None
        self.in_row = False
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "option":
            self.option = dict(attrs).get("value")
        if tag == "tr" and "data-id" in dict(attrs):
            self.in_row = True

    def handle_data(self, data):
        if self.option:
            self.options[self.option] = data.strip()
        if self.in_row:
            self.rows.append(data.strip())

    def handle_endtag(self, tag):
        if tag == "option":
            self.option = None
        if tag == "tr":
            self.in_row = False


class ExpenseEvidence(unittest.TestCase):
    def setUp(self):
        self.claim = SimpleNamespace(status="APPROVED")
        self.repo = Mock(spec=["get", "save"])
        self.repo.get.return_value = self.claim
        self.api = runpy.run_path(str(FIXTURE / "server.py"), init_globals={"ClaimRepo": self.repo})

    def test_paid_is_a_filter_option_without_a_matching_example_row(self):
        page = EmployeePage()
        page.feed((FIXTURE / "ui.html").read_text(encoding="utf-8"))
        self.assertEqual(page.options["PAID"], "已打款")
        self.assertIn("待审批", page.rows)
        self.assertNotIn("已打款", page.rows)
        self.assertNotIn("MANAGER_OK", page.options)

    def test_finance_can_record_paid_without_a_bank_event(self):
        self.api["force_settle_claim"](SimpleNamespace(role="finance_admin"), "EX-1", "V-1")
        self.repo.save.assert_called_once_with(self.claim)
        self.assertEqual((self.claim.status, self.claim.voucher_no), ("PAID", "V-1"))

    def test_employee_cannot_perform_the_same_transition(self):
        with self.assertRaises(PermissionError):
            self.api["force_settle_claim"](SimpleNamespace(role="employee"), "EX-1", "V-1")
        self.repo.save.assert_not_called()
        self.assertEqual(self.claim.status, "APPROVED")

    def test_manager_approval_at_and_above_threshold(self):
        for amount, expected in [(5000, "APPROVED"), (5000.01, "MANAGER_OK")]:
            with self.subTest(amount=amount):
                self.claim.status = "SUBMITTED"
                self.claim.amount = amount
                self.api["review_claim"](SimpleNamespace(role="dept_manager"), "EX-1", "approve")
                self.assertEqual(self.claim.status, expected)


if __name__ == "__main__":
    unittest.main()
