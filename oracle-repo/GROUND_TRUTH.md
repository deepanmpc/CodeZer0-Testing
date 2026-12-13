# ShopLite Ground Truth

This is the human-readable companion to `GROUND_TRUTH.json`. It lists the questions a test engineer
can ask an AI code-explanation tool about this fixture, the facts a correct answer must contain, and
the facts it must not contain.

- **Questions:** 51 total
- **AST-verified:** 35 (proved by `tools/verify_oracle.py`)
- **Manual:** 16 (behavioural/descriptive facts, listed by the verifier for author review)
- **Categories:** repo-overview 5, file-level 9, function-level 11, cross-file 9, dependency 8,
  trap-specific 9

Run the proof from the toolkit root:

```bash
python tools/verify_oracle.py
```

## Questions and expected facts

| ID | Category | Question | Must include | Must not include | Verified by |
|---|---|---|---|---|---|
| GT-RO-01 | repo-overview | What is the entry point of ShopLite, and what does running it do? | `main.py`, `order` | - | manual |
| GT-RO-02 | repo-overview | Which top-level layers make up the ShopLite backend? | `config`, `models`, `services`, `api`, `utils`, `legacy` | - | manual |
| GT-RO-03 | repo-overview | How many production modules are in the shoplite package, excluding __init__.py files and tests? | `13` | - | ast |
| GT-RO-04 | repo-overview | Which production file is the longest, and is it over 400 lines? | `services/orders.py`, `400` | - | ast |
| GT-RO-05 | repo-overview | How does ShopLite store data, and is an external database required? | `InMemoryDatabase`, `in-memory` | - | manual |
| GT-FL-01 | file-level | Which configuration constants are defined in shoplite/config.py? | `TAX_RATE`, `SHIPPING_FLAT_FEE`, `FREE_SHIPPING_THRESHOLD` | - | ast |
| GT-FL-02 | file-level | Which classes are defined in shoplite/models/user.py? | `User`, `AdminUser` | `BaseModel` | ast |
| GT-FL-03 | file-level | Which class does shoplite/models/base.py define? | `BaseModel` | - | ast |
| GT-FL-04 | file-level | Which classes are defined in shoplite/models/order.py? | `LineItem`, `Order`, `OrderStatus` | - | ast |
| GT-FL-05 | file-level | Which __init__.py file in the shoplite package is empty (zero bytes)? | `shoplite/__init__.py` | - | ast |
| GT-FL-06 | file-level | Which production module contains non-ASCII customer names in its seed data? | `db.py` | `services/pricing.py` | ast |
| GT-FL-07 | file-level | Where is the ValidationError class defined? | `utils/validators.py` | - | ast |
| GT-FL-08 | file-level | Which modules are directly under shoplite/utils/? | `logging_utils.py`, `validators.py` | - | ast |
| GT-FL-09 | file-level | What demo data does InMemoryDatabase.seed load, and what does it parse? | `DEMO_USERS`, `created_at` | - | manual |
| GT-FN-01 | function-level | What is the signature of shoplite.services.pricing.calculate_total, including its default tax rate? | `items`, `tax_rate`, `0.07` | - | ast |
| GT-FN-02 | function-level | What is the signature of shoplite.services.orders.calculate_total, and how does it differ from the pricing one? | `order`, `include_shipping` | - | ast |
| GT-FN-03 | function-level | What does validators.validate_email return, and when does it raise? | `normalized`, `ValidationError` | - | manual |
| GT-FN-04 | function-level | What does logging_utils.log_call do to a function? | `log_call`, `wrapper` | - | manual |
| GT-FN-05 | function-level | Which methods does AdminUser define? | `is_admin`, `grant`, `can` | - | ast |
| GT-FN-06 | function-level | What does OrderService.bulk_create accept and return? | `payloads`, `Order` | - | manual |
| GT-FN-07 | function-level | What does InMemoryDatabase.seed do? | `seed`, `DEMO_USERS` | - | manual |
| GT-FN-08 | function-level | Which function validates a five-digit postal code, and where is it defined? | `validate_postal_code`, `utils/validators.py` | - | ast |
| GT-FN-09 | function-level | What does Router.dispatch_request do, and which decorator wraps it? | `dispatch_request`, `log_call` | - | ast |
| GT-FN-10 | function-level | What rules does validators.validate_quantity enforce? | `integer`, `positive` | - | manual |
| GT-FN-11 | function-level | What does OrderService.summary_rows return, and where is it used? | `summary_rows`, `main.py` | - | manual |
| GT-XF-01 | cross-file | Which production modules call validate_email? (Exclude tests.) | `api/routes.py`, `models/user.py`, `services/orders.py` | `legacy/discounts.py` | ast |
| GT-XF-02 | cross-file | Trace a POST /orders request from the router to persistence. | `Router`, `OrderService`, `InMemoryDatabase` | - | manual |
| GT-XF-03 | cross-file | Which production modules import shoplite.config? | `api/routes.py`, `services/notifications.py`, `services/orders.py`, `services/pricing.py` | `db.py` | ast |
| GT-XF-04 | cross-file | Which production modules import shoplite.services.orders? | `api/routes.py`, `main.py` | `services/pricing.py` | ast |
| GT-XF-05 | cross-file | Which production modules import shoplite.db? | `api/routes.py`, `main.py`, `services/orders.py` | `services/pricing.py` | ast |
| GT-XF-06 | cross-file | Which module builds customer notifications, and which module sends them? | `services/notifications.py`, `services/orders.py` | - | manual |
| GT-XF-07 | cross-file | Where is demo seed data loaded into the database during normal application startup? | `main.py`, `seed` | - | manual |
| GT-XF-08 | cross-file | Where is OrderService instantiated, and what dependency is injected? | `api/routes.py`, `main.py`, `InMemoryDatabase` | - | manual |
| GT-XF-09 | cross-file | Which modules compute or reference tax, and which rate does each use? | `pricing.py`, `orders.py`, `0.07`, `0.0825` | - | manual |
| GT-DP-01 | dependency | Which third-party packages does requirements.txt pin, and how many are there? | `4`, `python-dateutil`, `requests`, `rich`, `tabulate` | `pytest` | ast |
| GT-DP-02 | dependency | Where is python-dateutil used? | `db.py`, `isoparse` | - | ast |
| GT-DP-03 | dependency | Where is rich used? | `notifications.py`, `Console` | - | ast |
| GT-DP-04 | dependency | Where is tabulate used? | `main.py`, `tabulate` | - | ast |
| GT-DP-05 | dependency | Does the application use a web framework or a real database driver? | `no` | - | manual |
| GT-DP-06 | dependency | Which standard-library collection is used to count order statuses, and where? | `Counter`, `services/orders.py` | - | ast |
| GT-DP-07 | dependency | Which production modules (excluding package __init__.py files) import shoplite.models.order? | `db.py`, `api/routes.py`, `main.py`, `services/orders.py`, `services/pricing.py` | `models/user.py` | ast |
| GT-DP-08 | dependency | Which module uses each of the imported third-party libraries? | `db.py`, `main.py`, `notifications.py`, `dateutil`, `tabulate`, `rich` | `requests` | ast |
| GT-TR-01 | trap-specific | There are two calculate_total functions. Which modules define them, and which one includes shipping? | `pricing.calculate_total`, `orders.calculate_total`, `shipping` | `legacy/discounts.py` | ast |
| GT-TR-02 | trap-specific | Which function's docstring claims it returns a tuple but actually returns a dict? | `pricing.tax_breakdown`, `tuple`, `dict` | `orders.calculate_total` | ast |
| GT-TR-03 | trap-specific | Is legacy.discounts.apply_legacy_discount dead code? | `apply_legacy_discount`, `legacy/discounts.py`, `zero` | - | ast |
| GT-TR-04 | trap-specific | Which pinned requirement is never imported anywhere in the repository? | `requests` | `rich`, `tabulate` | ast |
| GT-TR-05 | trap-specific | Which method does AdminUser override from its ancestors? | `is_admin` | - | ast |
| GT-TR-06 | trap-specific | How many functions are decorated with @log_call, and which are they? | `4`, `pricing.calculate_total`, `OrderService.create_order`, `validate_email`, `dispatch_request` | `notifications.send` | ast |
| GT-TR-07 | trap-specific | What is the inheritance chain from AdminUser to the root model? | `AdminUser`, `User`, `BaseModel` | - | ast |
| GT-TR-08 | trap-specific | Where is TAX_RATE overridden, and what value is used instead? | `services/pricing.py`, `0.07`, `0.0825` | - | ast |
| GT-TR-09 | trap-specific | Which function builds a validator using nested closures? | `make_line_validator`, `services/orders.py` | - | ast |

## Module dependency graph

Solid arrows are imports between production modules. Dotted arrows are third-party imports.

```mermaid
graph TD
  main[shoplite/main.py] --> db[shoplite/db.py]
  main --> orders_service[shoplite/services/orders.py]
  main --> order_model[shoplite/models/order.py]
  main --> logging[shoplite/utils/logging_utils.py]

  routes[shoplite/api/routes.py] --> config[shoplite/config.py]
  routes --> db
  routes --> orders_service
  routes --> user_model[shoplite/models/user.py]
  routes --> order_model
  routes --> validators[shoplite/utils/validators.py]
  routes --> logging

  db --> order_model
  db --> user_model

  orders_service --> config
  orders_service --> db
  orders_service --> order_model
  orders_service --> user_model
  orders_service --> notifications[shoplite/services/notifications.py]
  orders_service --> validators
  orders_service --> logging

  pricing[shoplite/services/pricing.py] --> config
  pricing --> order_model
  pricing --> logging

  notifications --> config
  user_model --> base[shoplite/models/base.py]
  user_model --> validators
  order_model --> base
  validators --> logging

  legacy[shoplite/legacy/discounts.py]

  db -.-> dateutil[(python-dateutil)]
  notifications -.-> rich[(rich)]
  main -.-> tabulate[(tabulate)]
```

## Key call graph

`validate_email` fan-in is exactly three call sites (the decorator is not a call site).

```mermaid
graph LR
  VE[validators.validate_email]
  dispatch[Router.dispatch_request] --> RU[Router.create_user]
  RU -->|calls| VE
  RU --> USER[User.__init__]
  USER -->|calls| VE
  dispatch --> RO[Router.create_order]
  RO --> SVC[OrderService.create_order]
  SVC -->|calls| VE
  SVC --> DB[(InMemoryDatabase.add_order)]
  SVC --> CALC[orders.calculate_total]
  dispatch --> GO[Router.get_order]
  GO --> SUM[summarize]
  SUM --> CALC
  PRICE[pricing.calculate_total]
```

`orders.calculate_total` and `pricing.calculate_total` share a name but are different functions in
different modules. The pricing version applies a 0.07 demo tax rate and no shipping; the orders
version uses `config.TAX_RATE` (0.0825) and includes shipping by default.
