ALL SERVE PHASE 2 — LOCAL DEVELOPMENT PROTOTYPE
Run on a computer with Python 3:
  python -m venv .venv
  .venv/bin/python -m pip install -r requirements.txt
  .venv/bin/python app.py
Open http://127.0.0.1:5000
Run tests: python -m unittest -v
Data is saved in allserve.db in the working directory; set ALLSERVE_DB to choose another location.
Do not expose this demo to the public internet. It has no authentication, OTP, production security, or payment integration. Vendor verification is not exposed in the demo interface; test fixtures can mark a vendor verified. The 12.5% fee uses integer PKR rounding half up per order; only completed/settled orders count. No tax or payment deduction included. Phase 1 browser data is not automatically imported.
