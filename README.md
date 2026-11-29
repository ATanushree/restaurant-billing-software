RestoFlow — Restaurant Billing Software
A restaurant billing and management application created for the GURU AI Technologies practical assignment.
Features
Admin and Cashier login with role-based permissions
Dashboard with today's sales, bill/order totals, Cash/UPI/Card summary, and top-selling items
Menu management for six categories, search, veg/non-veg, availability
10 tables (T1–T10) with Free/Running status
Dine-In and Takeaway orders with quantity controls
Automatic bill numbers, discounts (amount or percentage), GST 5% split into CGST 2.5% + SGST 2.5%, round-off
Cash, UPI, Card and split payments
Bill history, search, date filtering, bill details and cancellation
Daily sales, payment-mode and item-wise reports; print/save as PDF
SQLite database created automatically; sample menu, tables and demo users seeded on first run
Tech Stack
Python 3
Flask
SQLite
HTML, CSS, JavaScript
Requirements
Python 3.9 or newer recommended.
Run Locally
Download and extract the project ZIP.
Open the extracted restaurant_billing_software folder in VS Code.
Open a terminal in that folder.
(Recommended) Create a virtual environment:
Windows: py -m venv .venv then .venv\\Scripts\\activate
macOS/Linux: python3 -m venv .venv then source .venv/bin/activate
Install dependencies: pip install -r requirements.txt
Run: python app.py
Open http://127.0.0.1:5000 in Chrome.
Demo Login Credentials
Admin: username admin, password Admin@123
Cashier: username cashier, password Cashier@123
Database
The SQLite database file restaurant.db is automatically created in the project folder on first run. It stores user accounts, menu items, tables, orders, bills, bill items, and payments.
Payment Note
No real payment gateway is integrated. Cash, UPI and Card are recorded as payment modes only.
Demo Video Checklist (3–5 minutes)
Show the application running and demonstrate: login; menu; create an order; bill and payment; bill history; reports. If you cannot run the app, do not label a repository/code walkthrough as a live application demo.
Important
This is a demonstration project. Before public production deployment, replace the demo secret key, improve production authentication/security, and use a production WSGI server. SQLite persistence on a hosting provider depends on its storage configuration.
