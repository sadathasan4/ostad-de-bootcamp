"""
Tests for rules.py.

Run them from the project folder:

    python -m unittest discover -s tests -v

These run in well under a second and need no CSV file, no database and no
network. That is only possible because rules.py does no I/O. When someone
says "write it so it can be tested", this is what they mean — not a
testing library, just functions that take values and return values.

Every test below is a bug somebody will actually hit.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rules  # noqa: E402


def row(**over):
    """A valid row, with any field overridden by keyword."""
    base = {
        "order_id": "ORD30001", "order_date": "2026-11-05", "store": "Mirpur",
        "customer_name": "Rahim Uddin", "sku": "SKU-1002",
        "product": "Soybean Oil 2L", "category": "Grocery", "quantity": "2",
        "unit_price": "350.00", "amount": "700.00", "payment": "bkash",
        "status": "delivered",
    }
    base.update(over)
    return [base[c] for c in rules.COLUMNS]


class TestMoney(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(rules.clean_money("350.00"), 350.0)

    def test_thousands_separator(self):
        self.assertEqual(rules.clean_money("1,240.50"), 1240.5)

    def test_currency_prefix(self):
        self.assertEqual(rules.clean_money("BDT 350.00"), 350.0)
        self.assertEqual(rules.clean_money("Tk 99"), 99.0)

    def test_rubbish_raises(self):
        with self.assertRaises(ValueError):
            rules.clean_money("N/A")


class TestDate(unittest.TestCase):
    def test_iso_passes_through(self):
        self.assertEqual(rules.clean_date("2026-11-05"), "2026-11-05")

    def test_textual_month(self):
        self.assertEqual(rules.clean_date("05-Nov-2026"), "2026-11-05")

    def test_ambiguous_slash_is_rejected(self):
        # 05/11/2026 is two different days depending on where you live.
        # Guessing would move an order by six months.
        with self.assertRaises(rules.RejectError):
            rules.clean_date("05/11/2026")


class TestAccepts(unittest.TestCase):
    def test_clean_row(self):
        rec, fixes = rules.parse_row(row(), set())
        self.assertEqual(rec["order_id"], "ORD30001")
        self.assertEqual(rec["quantity"], 2)
        self.assertEqual(rec["amount"], 700.0)
        self.assertEqual(fixes, [])

    def test_repairs_are_reported_not_hidden(self):
        rec, fixes = rules.parse_row(
            row(customer_name="  Rahim Uddin ", payment="BKASH",
                amount="700.00"), set())
        self.assertEqual(rec["customer_name"], "Rahim Uddin")
        self.assertEqual(rec["payment"], "bkash")
        self.assertTrue(fixes, "a repaired row must say what was repaired")

    def test_comma_amount_is_repaired(self):
        rec, _ = rules.parse_row(
            row(quantity="2", unit_price="620.25", amount="1,240.50"), set())
        self.assertEqual(rec["amount"], 1240.5)


class TestRejects(unittest.TestCase):
    def reject_category(self, **over):
        with self.assertRaises(rules.RejectError) as caught:
            rules.parse_row(row(**over), set())
        return caught.exception.category

    def test_missing_order_id(self):
        self.assertEqual(self.reject_category(order_id=""), "order_id missing")

    def test_missing_sku(self):
        self.assertEqual(self.reject_category(sku=""), "sku missing")

    def test_quantity_word(self):
        self.assertEqual(self.reject_category(quantity="two"),
                         "quantity not a number")

    def test_quantity_zero(self):
        self.assertEqual(self.reject_category(quantity="0"),
                         "quantity zero or negative")

    def test_bad_price(self):
        self.assertEqual(self.reject_category(unit_price="free"),
                         "unit_price not a number")

    def test_short_row(self):
        with self.assertRaises(rules.RejectError) as caught:
            rules.parse_row(row()[:10], set())
        self.assertEqual(caught.exception.category, "wrong field count")

    def test_amount_must_agree_with_quantity_times_price(self):
        # The row parses perfectly. Every field is the right type.
        # It still cannot be true.
        self.assertEqual(
            self.reject_category(quantity="2", unit_price="350.00",
                                 amount="900.00"),
            "amount disagrees with quantity x price")

    def test_rounding_is_tolerated(self):
        # One paisa of rounding is not a data quality problem.
        rec, _ = rules.parse_row(
            row(quantity="3", unit_price="33.33", amount="99.99"), set())
        self.assertEqual(rec["quantity"], 3)

    def test_duplicate_is_rejected_on_second_sight(self):
        seen = set()
        rec, _ = rules.parse_row(row(order_id="ORD1"), seen)
        seen.add(rec["order_id"])
        with self.assertRaises(rules.RejectError) as caught:
            rules.parse_row(row(order_id="ORD1"), seen)
        self.assertEqual(caught.exception.category, "duplicate order_id")

    def test_unknown_payment_is_not_guessed(self):
        # "bkassh" is probably bkash. We do not act on probably.
        self.assertEqual(self.reject_category(payment="bkassh"),
                         "unknown payment method")


if __name__ == "__main__":
    unittest.main()
