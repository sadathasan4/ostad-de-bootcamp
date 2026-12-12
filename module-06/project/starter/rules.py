"""
What counts as good data.

Rule for this file: no open(), no print(), no logging. Values in, values
out. That is what makes tests/test_rules.py possible and fast.
"""

COLUMNS = ["order_id", "order_date", "store", "customer_name", "sku",
           "product", "category", "quantity", "unit_price", "amount",
           "payment", "status"]

PAYMENTS = {"bkash", "nagad", "rocket", "card", "cash on delivery"}
STATUSES = {"delivered", "cancelled", "returned"}

# TODO name your tolerance. A bare 0.01 in the middle of a function is a
# question; a named constant is an answer.
AMOUNT_TOLERANCE = 0.01


class RejectError(Exception):
    """This row cannot be trusted.

    TODO give it two parts: a human `message` saying exactly which value
    was wrong, and a short fixed `category` for counting. If you only
    keep the message, every reject is unique and your summary becomes
    forty categories of one.
    """


def clean_money(text):
    """'1,240.50' -> 1240.5 ; 'BDT 350.00' -> 350.0 ; 'Tk 99' -> 99.0

    TODO strip currency prefixes and thousands separators, then float().
    Let ValueError escape — the caller decides it is a rejection.
    """
    raise NotImplementedError


def clean_date(text):
    """Accept '2026-11-05' and '05-Nov-2026'. Reject '05/11/2026'.

    TODO the slash form must raise. It is the 5th of November to half the
    world and the 11th of May to the other half, and the file does not
    say which.
    """
    raise NotImplementedError


def parse_row(row, seen_ids):
    """Return (record, fixes), or raise RejectError.

    fixes is a list of short strings naming every repair you made, so the
    run report can count them. A silent repair is just a quieter bug.

    seen_ids is passed in rather than kept here, so this function has no
    memory between calls and stays easy to test.

    TODO, roughly in this order:
      field count -> order_id and sku present -> not a duplicate ->
      date -> quantity -> unit_price and amount -> amount agrees with
      quantity x unit_price -> payment, status, category vocabulary
    """
    raise NotImplementedError
