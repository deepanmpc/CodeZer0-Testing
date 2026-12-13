# ShopLite

ShopLite is a small, self-contained Python e-commerce backend used as a **controlled test fixture**
for evaluating how well an AI code assistant explains an unfamiliar repository. It is not a real
product: everything runs in memory, there are no network calls, no secrets, and no external
services.

The fixture deliberately contains same-named functions in different modules, a misleading
docstring, dead code, a config override, an unused dependency, and other details that separate a
careful explanation from a plausible-sounding one. The expected facts live in
[`GROUND_TRUTH.json`](GROUND_TRUTH.json) with a human-readable companion in
[`GROUND_TRUTH.md`](GROUND_TRUTH.md).

## Layout

```text
shoplite/
├─ config.py                    # tax, shipping and threshold constants
├─ db.py                        # in-memory store with demo seed data
├─ main.py                      # demo entry point (prints an order summary table)
├─ models/
│  ├─ base.py                   # BaseModel
│  ├─ user.py                   # User, AdminUser
│  └─ order.py                  # LineItem, Order, OrderStatus
├─ services/
│  ├─ pricing.py                # price/tax helpers
│  ├─ orders.py                 # order creation, validation, summaries
│  └─ notifications.py          # customer notification text
├─ api/routes.py                # tiny dispatcher-style router
├─ utils/
│  ├─ validators.py             # email/postal/quantity validation
│  └─ logging_utils.py          # logging setup and @log_call decorator
└─ legacy/discounts.py          # legacy discount helper
tests/                          # pytest suite covering the fixture behaviour
```

## Requirements

Python 3.11+ and the pinned packages in [`requirements.txt`](requirements.txt).
`pytest` is only needed to run the test suite.

## Run

From this directory:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m shoplite.main
```

`python -m shoplite.main` seeds three demo users, creates one demo order, and prints a summary
table.

## Test

From this directory, with the virtual environment active:

```bash
pip install pytest
pytest -q
```

All tests are offline and deterministic.
