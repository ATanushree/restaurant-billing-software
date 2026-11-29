# RestoFlow — Restaurant Billing Software

A complete small-restaurant billing and management application built for the GURU AI Technologies practical task.

## Features
- Admin and Cashier login with role-based permissions
- Dashboard: today's sales, bill/order counts, Cash/UPI/Card totals and top-selling items
- Menu CRUD for six required categories, search, veg/non-veg and availability
- 10 tables (T1–T10), Free/Running status
- Dine-In and Takeaway orders with quantity controls
- Automatic bill numbers, discount (amount or percentage), GST 5% split into CGST 2.5% + SGST 2.5%, round-off
- Cash, UPI, Card and split payments
- Bill history, search, date filtering, bill detail, cancellation
- Daily report, payment mode report, item-wise sales, print/save PDF
- SQLite database is created automatically; sample menu and users are seeded on first run

## Tech stack
- Python 3
- Flask
- SQLite
- HTML, CSS, JavaScript

## Requirements
Python 3.9 or newer recommended.

## Run locally
1. Extract the ZIP file.
2. Open the extracted `restaurant_billing_software` folder in VS Code.
3. Open VS Code Terminal in that folder.
4. Create a virtual environment (optional but recommended):
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Start: `python app.py`
7. Open **http://127.0.0.1:5000** in Chrome.

## Demo credentials
- **Admin:** `admin` / `Admin@123`
- **Cashier:** `cashier` / `Cashier@123`

Admin can manage menu items. Cashier can create orders/bills and view history/reports.

## Notes
- This is a demonstration project. No real payment gateway is integrated; payment modes only record payment allocation as requested.
- Database file `restaurant.db` is created in the project directory on first run.
- GST is calculated on the discounted subtotal. Bill totals are rounded to the nearest rupee; the round-off amount is displayed.
- Use the browser's Print dialog and choose “Save as PDF” to download a bill or report.
- Before public deployment, change the Flask secret key, use stronger production authentication/configuration, and deploy behind a production WSGI server.

## Suggested demo video (3–5 minutes)
1. Login as Admin; show dashboard.
2. Open Menu Management; add/edit an item and demonstrate search/category filtering.
3. Show T1–T10 and Free/Running table states.
4. Create a Dine-In order, add items, change quantities, choose a table.
5. Apply a discount, show GST breakdown, record Cash/UPI/Card or split payment.
6. Print/save the bill as PDF.
7. Show Bill History, open a bill and cancellation option.
8. Show Reports and print the daily summary.
9. Logout and login as Cashier to show role-based restrictions.
