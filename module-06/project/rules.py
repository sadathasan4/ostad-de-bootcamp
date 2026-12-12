"""
The rules: what a good row looks like, what can be repaired, what cannot.

Nothing in this file reads a file, writes a file, or prints anything. Every
function takes values and returns values. That is on purpose — it is why
tests/test_rules.py can exist and run in a tenth of a second.

If you find yourself wanting to open() or print() in here, the thing you
are writing belongs in outputs.py or clean_retail.py instead.
"""

from datetime import datetime

COLUMNS = ["order_id", "order_date", "store", "customer_name", "sku",
           "product", "category", "quantity", "unit_price", "amount",
           "payment", "status"]

# Values we accept after normalising. Anything else is a reject, not a fix —
# we will not guess what "bkassh" was supposed to mean.
PAYMENTS = {"bkash", "nagad", "rocket", "card", "cash on delivery"}
STATUSES = {"delivered", "cancelled", "returned"}

MONTHS = {"jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
          "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12}

# amount is allowed to differ from quantity * unit_price by this much,
# to absorb honest rounding. Anything beyond it is a real disagreement.
AMOUNT_TOLERANCE = 0.01


class RejectError(Exception):
    """This row cannot be trusted.

    Two pieces, on purpose. `message` is for the human who has to fix the
    source file. `category` is a short fixed slug for counting.

    If you only keep the message, every reject looks unique — "amount
    109.88 != ..." and "amount 4256.00 != ..." become two different
    problems in your summary, and a report with forty one-row categories
    tells nobody anything. The category is what makes the summary useful.
    """

    def __init__(self, message, category):
        super().__init__(message)
        self.message = message
        self.category = category


def clean_money(text):
    """'1,240.50' -> 1240.5 ;  'BDT 350.00' -> 350.0 ;  'Tk 99' -> 99.0

    Currency symbols and thousands separators are formatting, not data.
    Stripping them is a repair, not a guess.
    """
    s = str(text).strip()
    for prefix in ("BDT", "Tk", "TK", "৳"):
        if s.upper().startswith(prefix.upper()):
            s = s[len(prefix):].strip()
    s = s.replace(",", "").replace("৳", "").strip()
    return float(s)          # caller turns ValueError into a RejectError


def clean_date(text):
    """Accept '2026-11-05' and '05-Nov-2026'. Reject '05/11/2026'.

    The slash form is rejected on purpose. 05/11/2026 is the 5th of
    November to half the world and the 11th of May to the other half, and
    the file does not say which. Guessing here would silently move an
    order by six months.
    """
    s = str(text).strip()

    try:
        return datetime.strptime(s, "%Y-%m-%d").date().isoformat()
    except ValueError:
        pass

    parts = s.split("-")
    if len(parts) == 3 and parts[1][:3].lower() in MONTHS:
        try:
            day = int(parts[0])
            month = MONTHS[parts[1][:3].lower()]
            year = int(parts[2])
            return datetime(year, month, day).date().isoformat()
        except ValueError:
            pass

    raise RejectError(f"date cannot be read without guessing: {s!r}",
                      "unreadable date")


def parse_row(row, seen_ids):
    """Turn one raw row into a clean record.

    Returns (record, fixes) where fixes is a list of short strings naming
    every repair made. Raises RejectError if the row cannot be saved.

    seen_ids is the set of order_ids already accepted. It is passed in
    rather than kept here, so this function stays easy to test.
    """
    fixes = []

    if len(row) != len(COLUMNS):
        raise RejectError(
            f"row has {len(row)} fields, expected {len(COLUMNS)}",
            "wrong field count")

    rec = {}
    for name, value in zip(COLUMNS, row):
        text = str(value)
        stripped = text.strip()
        if stripped != text:
            fixes.append(f"trimmed spaces in {name}")
        rec[name] = stripped

    # ---- identity ----
    if not rec["order_id"]:
        raise RejectError("order_id is empty", "order_id missing")
    if not rec["sku"]:
        raise RejectError("sku is empty", "sku missing")
    if rec["order_id"] in seen_ids:
        raise RejectError(f"duplicate order_id {rec['order_id']}",
                          "duplicate order_id")

    # ---- date ----
    iso = clean_date(rec["order_date"])
    if iso != rec["order_date"]:
        fixes.append("normalised order_date")
    rec["order_date"] = iso

    # ---- quantity ----
    try:
        rec["quantity"] = int(rec["quantity"])
    except ValueError:
        raise RejectError(
            f"quantity is not a whole number: {rec['quantity']!r}",
            "quantity not a number")
    if rec["quantity"] <= 0:
        raise RejectError(f"quantity is {rec['quantity']}",
                          "quantity zero or negative")

    # ---- money ----
    try:
        rec["unit_price"] = clean_money(rec["unit_price"])
    except ValueError:
        raise RejectError(
            f"unit_price is not a number: {rec['unit_price']!r}",
            "unit_price not a number")

    raw_amount = rec["amount"]
    try:
        rec["amount"] = clean_money(raw_amount)
    except ValueError:
        raise RejectError(f"amount is not a number: {raw_amount!r}",
                          "amount not a number")
    if f"{rec['amount']:.2f}" != str(raw_amount).strip():
        fixes.append("normalised amount")

    # ---- the row has to agree with itself ----
    expected = round(rec["quantity"] * rec["unit_price"], 2)
    if abs(expected - rec["amount"]) > AMOUNT_TOLERANCE:
        raise RejectError(
            f"amount {rec['amount']:.2f} != quantity x unit_price "
            f"({rec['quantity']} x {rec['unit_price']:.2f} = {expected:.2f})",
            "amount disagrees with quantity x price")

    # ---- controlled vocabulary ----
    lowered = rec["payment"].lower()
    if lowered != rec["payment"]:
        fixes.append("lowercased payment")
    if lowered not in PAYMENTS:
        raise RejectError(f"unknown payment method: {rec['payment']!r}",
                          "unknown payment method")
    rec["payment"] = lowered

    status = rec["status"].lower()
    if status != rec["status"]:
        fixes.append("lowercased status")
    if status not in STATUSES:
        raise RejectError(f"unknown status: {rec['status']!r}",
                          "unknown status")
    rec["status"] = status

    category = rec["category"].title()
    if category != rec["category"]:
        fixes.append("normalised category case")
    rec["category"] = category

    return rec, fixes
