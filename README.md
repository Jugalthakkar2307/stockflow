# StockFlow — Inventory Management & Analytics

StockFlow is a Python Flask web application designed to manage inventory, track stock movements, and analyze business performance.

![StockFlow Dashboard](screenshots/dashboard.png)

## Features

- **Dashboard:** Inventory overview, stock figures, and monthly sales chart.
- **Product Management:** Add, edit, delete, and search products.
- **Stock Management:** Record stock additions, sales, damaged goods, and stock corrections.
- **Inventory Valuation:** Track cost price and selling price separately.
- **Analytics:** ABC analysis, product revenue, reorder recommendations, and dead stock analysis.
- **CSV Tools:** Import inventory data with data cleaning and export records.
- **Authentication:** Login system with password hashing.
- **Alerts:** Low-stock alerts and inventory monitoring.

## Tech Stack

- Python
- Flask
- SQLite
- Pandas
- Chart.js
- HTML, CSS, JavaScript

## Installation (Windows)

### 1. Clone the repository

```powershell
git clone https://github.com/Jugalthakkar2307/stockflow.git
cd stockflow
```

### 2. Create and activate a virtual environment

```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Install dependencies

```powershell
pip install -r requirements.txt
```

### 4. Initialize a fresh sample database

Run these commands in order:

```powershell
python init_db.py
python migrate_unit_price.py
python migrate_movement_reasons.py
python migrate_cost_price.py
```

**Important:** `init_db.py` drops and recreates database tables. Run this sequence only when creating a fresh sample database. Do not run it against an existing database containing data you want to preserve.

### 5. Start the application

```powershell
python app.py
```

Open http://127.0.0.1:5000 in your browser and create an account.

## Run Automated Tests

StockFlow includes automated tests using Python's built-in `unittest` framework.

```powershell
python -m unittest -v test_app
```

The tests use a temporary database copy to protect the original inventory data.

## Sample Data

The initialization script generates sample inventory records for demonstration and testing. This data is not connected to a real business.

## Project Structure

```text
stockflow/
├── screenshots/
│   └── dashboard.png
├── static/
├── templates/
├── analytics.py
├── app.py
├── auth.py
├── csv_tools.py
├── extras.py
├── init_db.py
├── migrate_cost_price.py
├── migrate_movement_reasons.py
├── migrate_unit_price.py
├── test_app.py
├── requirements.txt
└── README.md
```

## Author

Jugal Thakkar