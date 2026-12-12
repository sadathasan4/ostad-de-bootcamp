"""
Write these first. Seriously.

    python -m unittest discover -s tests -v

Eight is the minimum. Each one should be a bug somebody will actually
hit, not a test that the language works.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import rules  # noqa: E402


def row(**over):
    """A valid row, with any field overridden by keyword.

    A helper like this is why these tests stay readable. Without it every
    test starts with a twelve-item list and the one value that matters is
    buried in the middle.
    """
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
    def test_thousands_separator(self):
        self.assertEqual(rules.clean_money("1,240.50"), 1240.5)

    # TODO currency prefix, plain number, rubbish raises ValueError


class TestDate(unittest.TestCase):
    def test_ambiguous_slash_is_rejected(self):
        with self.assertRaises(rules.RejectError):
            rules.clean_date("05/11/2026")

    # TODO iso passes through, 05-Nov-2026 converts


class TestRejects(unittest.TestCase):
    def test_amount_must_agree_with_quantity_times_price(self):
        # Every field is the right type. The row still cannot be true.
        with self.assertRaises(rules.RejectError):
            rules.parse_row(row(quantity="2", unit_price="350.00",
                                amount="900.00"), set())

    # TODO missing order_id, missing sku, quantity as a word, quantity 0,
    # bad price, short row, duplicate id, unknown payment


if __name__ == "__main__":
    unittest.main()
