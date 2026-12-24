# StockFlow: Inventory Management and Analytics

A web app to manage stock and decide what to reorder.

![Dashboard](screenshots/dashboard.png)

## Features
- Dashboard with live stock figures and charts
- Add, edit, delete and search products; stock in and out
- Reorder alerts, dead stock and ABC analysis
- CSV import (with data cleaning) and export
- Login with hashed passwords, dark mode, notifications
- Automated tests

## Tech Stack
Python, Flask, SQLite, pandas, Chart.js, HTML, CSS, JavaScript

## Run Locally (Windows)
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python init_db.py
python app.py
```
Open http://127.0.0.1:5000 and create the admin account.

## Note
The data is randomly generated sample data.

## Author
Jugal Thakkar
## Screenshot

![Dashboard](c:\Users\dell\AppData\Local\Packages\Microsoft.Paint_8wekyb3d8bbwe\TempState\dashboard.png)
