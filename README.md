# E-Commerce Sales Performance Dashboard

An interactive dashboard to analyze e-commerce sales, revenue, profit and orders.

**Tech stack:** Python, Flask, Pandas, HTML5, CSS3, JavaScript, Chart.js

![Dashboard screenshot](screenshot.png)

## Features
- KPI cards: revenue, profit, orders, average order value, profit margin, return rate
- Charts for monthly trend, category, top products, region, payment method and order status
- Date, category and region filters, plus click-to-filter on charts
- CSV export, dark mode, responsive layout
- Data cleaning with Pandas (duplicates, invalid quantities, missing regions, inconsistent category names)

## Run locally (Python 3.10+)
```bash
python -m venv venv
venv\Scripts\activate        # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Tests
```bash
pip install pytest
python -m pytest tests
```

## API
| Endpoint | Description |
|---|---|
| `/api/filters` | Filter options and data cleaning report |
| `/api/dashboard` | KPIs and chart data (`start`, `end`, `category`, `region`) |
| `/api/export` | Filtered rows as CSV |

## Data
The data is synthetic sample data created by `generate_data.py`. It is not real company data.
