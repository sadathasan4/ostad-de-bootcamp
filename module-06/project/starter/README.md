# Starter scaffold

Three empty modules with the function signatures and the docstrings that
explain what each one owes the others. Copy this folder into your own
repo and fill it in.

```bash
cp -r module-06/project/starter ~/de-bootcamp/data-engineering-journey/project-01
```

Work in this order — it is the order that keeps you unstuck:

1. `rules.py` + `tests/test_rules.py`, together, before anything else.
   Get `parse_row` right on ten hand-typed rows.
2. `outputs.py` — the four writers. Boring on purpose.
3. `clean_retail.py` — argparse, settings, the loop, the report.

If you start with the CLI you will spend an evening debugging argparse
while the actual rules are still wrong.
