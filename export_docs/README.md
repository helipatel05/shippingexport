# AAYU EXIM — Export Documents Management System

A complete web application to manage export shipments and auto-generate
Export Invoice, Packing List, Tax Invoice, and Self-Sealing Annexure documents.

---

## Files in this project

```
export_docs/
├── schema.sql          ← MySQL database schema (run this first)
├── app.py              ← Python/Flask backend API
├── requirements.txt    ← Python dependencies
├── templates/
│   └── index.html      ← Full web UI (served by Flask)
└── README.md
```

---

## Step 1 — MySQL Setup

Make sure MySQL is installed. Then:

```bash
# Log in to MySQL
mysql -u root -p

# Run the schema
source /path/to/export_docs/schema.sql;
# OR
mysql -u root -p < schema.sql
```

This creates:
- Database `aayu_exim`
- All tables (consigner, buyer, notify_party, manufacturer, product, shipment, etc.)
- Default AAYU EXIM consigner, buyer, and product from the sample invoice

---

## Step 2 — Python Setup

```bash
cd export_docs

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# Install dependencies
pip install -r requirements.txt
```

---

## Step 3 — Configure Database Password

Edit `app.py`, find the `DB_CONFIG` block and update:

```python
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "YOUR_MYSQL_PASSWORD_HERE",   ← change this
    "database": "aayu_exim",
}
```

Or use environment variables (recommended for production):
```bash
export DB_PASSWORD=your_password
export DB_USER=root
```

---

## Step 4 — Run the App

```bash
python app.py
```

Open your browser: **http://localhost:5000**

---

## Step 5 — Load Sample Data (EXP/015/25-26)

On first run, click the **Seed DB** button in the UI, or call:
```bash
curl -X POST http://localhost:5000/api/seed
```

This imports shipment EXP/015/25-26 from your uploaded PDFs.

---

## How to Use

### Dashboard
- See all shipments at a glance with totals
- Click 📄 to view/print all 4 documents for a shipment
- Click ✏️ to edit, 🗑 to delete

### New Shipment
1. Click **+ New Shipment**
2. Fill **Basic Info** tab: invoice details, buyer, logistics
3. Fill **Goods & Containers** tab: line items + container seal numbers
4. Fill **Customs & Finance** tab: exchange rate, IGST, permissions
5. Click **Save Shipment**

### Document Generation
Click 📄 on any shipment to open the document viewer.
Tabs: **Export Invoice** | **Packing List** | **Tax Invoice** | **Self-Sealing Annexure**
Use **🖨 Print** button or Ctrl+P to print / save as PDF.

### Master Data
- **Buyers** page: add new consignees
- **Products** page: add new tile sizes / products

---

## Database Tables

| Table | Purpose |
|-------|---------|
| `consigner` | Your company (AAYU EXIM) details |
| `buyer` | Foreign buyers / consignees |
| `notify_party` | Notify party for shipping |
| `manufacturer` | Stuffing location for annexure |
| `product` | Product catalog (tiles, etc.) |
| `shipment` | One row per invoice/shipment |
| `shipment_item` | Line items on the invoice |
| `container` | Container & seal details |
| `supplier_invoice` | Purchase-side invoice data |
| `v_shipment_summary` | Summary view for listings |

---

## API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | /api/shipments | List all shipments |
| POST | /api/shipments | Create shipment |
| GET | /api/shipments/:id | Get full shipment detail |
| PUT | /api/shipments/:id | Update shipment |
| DELETE | /api/shipments/:id | Delete shipment |
| GET | /api/shipments/:id/export-invoice | Document data |
| GET | /api/buyers | List buyers |
| POST | /api/buyers | Add buyer |
| GET | /api/products | List products |
| POST | /api/products | Add product |
| POST | /api/seed | Load sample data |
