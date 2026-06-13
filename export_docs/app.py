"""
AAYU EXIM - Export Documents Management System
Flask Backend — app.py
"""

from flask import Flask, request, jsonify, render_template, send_file
from flask_cors import CORS
import mysql.connector
import json
from decimal import Decimal
from datetime import date, datetime
import os

app = Flask(__name__)
CORS(app)

# ─────────────────────────────────────────────
# DB CONFIG — edit these to match your MySQL setup
# ─────────────────────────────────────────────
DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", 3306)),
    "user":     os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", "your_password_here"),
    "database": os.getenv("DB_NAME",     "aayu_exim"),
    "charset":  "utf8mb4",
}


def get_db():
    return mysql.connector.connect(**DB_CONFIG)


def serial(obj):
    """JSON-serialise Decimal and date objects."""
    if isinstance(obj, Decimal):
        return float(obj)
    if isinstance(obj, (date, datetime)):
        return obj.isoformat()
    raise TypeError(f"Type {type(obj)} not serialisable")


def query(sql, params=None, fetchone=False):
    conn = get_db()
    cur  = conn.cursor(dictionary=True)
    cur.execute(sql, params or ())
    rows = cur.fetchone() if fetchone else cur.fetchall()
    cur.close(); conn.close()
    return rows


def execute(sql, params=None):
    conn = get_db()
    cur  = conn.cursor()
    cur.execute(sql, params or ())
    last_id = cur.lastrowid
    conn.commit(); cur.close(); conn.close()
    return last_id


# ════════════════════════════════════════════════════════════════
# FRONTEND
# ════════════════════════════════════════════════════════════════
@app.route("/")
def index():
    return render_template("index.html")


# ════════════════════════════════════════════════════════════════
# REFERENCE DATA  (buyers, notify parties, products, consigners)
# ════════════════════════════════════════════════════════════════
@app.route("/api/buyers")
def get_buyers():
    rows = query("SELECT * FROM buyer ORDER BY company_name")
    return jsonify(json.loads(json.dumps(rows, default=serial)))

@app.route("/api/buyers", methods=["POST"])
def add_buyer():
    d = request.json
    lid = execute(
        "INSERT INTO buyer (company_name,address_line1,address_line2,city,country) VALUES(%s,%s,%s,%s,%s)",
        (d["company_name"], d.get("address_line1",""), d.get("address_line2",""),
         d.get("city",""), d.get("country",""))
    )
    return jsonify({"id": lid}), 201

@app.route("/api/notify-parties")
def get_notify():
    rows = query("SELECT * FROM notify_party ORDER BY company_name")
    return jsonify(json.loads(json.dumps(rows, default=serial)))

@app.route("/api/notify-parties", methods=["POST"])
def add_notify():
    d = request.json
    lid = execute(
        "INSERT INTO notify_party (company_name,address_line1,address_line2,city,country) VALUES(%s,%s,%s,%s,%s)",
        (d["company_name"], d.get("address_line1",""), d.get("address_line2",""),
         d.get("city",""), d.get("country",""))
    )
    return jsonify({"id": lid}), 201

@app.route("/api/products")
def get_products():
    rows = query("SELECT * FROM product ORDER BY description")
    return jsonify(json.loads(json.dumps(rows, default=serial)))

@app.route("/api/products", methods=["POST"])
def add_product():
    d = request.json
    lid = execute(
        """INSERT INTO product
           (description,hsn_code,unit,pcs_per_box,sqm_per_box,net_weight_per_box,gross_weight_per_box)
           VALUES(%s,%s,%s,%s,%s,%s,%s)""",
        (d["description"], d.get("hsn_code",""), d.get("unit","SQM"),
         d.get("pcs_per_box"), d.get("sqm_per_box"), d.get("net_weight_per_box"), d.get("gross_weight_per_box"))
    )
    return jsonify({"id": lid}), 201

@app.route("/api/consigners")
def get_consigners():
    rows = query("SELECT * FROM consigner WHERE is_active=1")
    return jsonify(json.loads(json.dumps(rows, default=serial)))

@app.route("/api/manufacturers")
def get_manufacturers():
    rows = query("SELECT * FROM manufacturer ORDER BY company_name")
    return jsonify(json.loads(json.dumps(rows, default=serial)))


# ════════════════════════════════════════════════════════════════
# SHIPMENTS — list, create, update, delete
# ════════════════════════════════════════════════════════════════
@app.route("/api/shipments")
def list_shipments():
    rows = query("SELECT * FROM v_shipment_summary ORDER BY invoice_date DESC")
    return jsonify(json.loads(json.dumps(rows, default=serial)))


@app.route("/api/shipments/<int:sid>")
def get_shipment(sid):
    shipment = query("SELECT * FROM shipment WHERE id=%s", (sid,), fetchone=True)
    if not shipment:
        return jsonify({"error": "Not found"}), 404
    shipment["items"]      = query("SELECT * FROM shipment_item WHERE shipment_id=%s ORDER BY sr_no", (sid,))
    shipment["containers"] = query("SELECT * FROM container WHERE shipment_id=%s ORDER BY seq_no", (sid,))
    shipment["supplier_invoices"] = query("SELECT * FROM supplier_invoice WHERE shipment_id=%s", (sid,))
    shipment["buyer"]      = query("SELECT * FROM buyer WHERE id=%s", (shipment["buyer_id"],), fetchone=True)
    shipment["consigner"]  = query("SELECT * FROM consigner WHERE id=%s", (shipment["consigner_id"],), fetchone=True)
    if shipment.get("notify_party_id"):
        shipment["notify_party"] = query("SELECT * FROM notify_party WHERE id=%s", (shipment["notify_party_id"],), fetchone=True)
    if shipment.get("manufacturer_id"):
        shipment["manufacturer"] = query("SELECT * FROM manufacturer WHERE id=%s", (shipment["manufacturer_id"],), fetchone=True)
    return jsonify(json.loads(json.dumps(shipment, default=serial)))


@app.route("/api/shipments", methods=["POST"])
def create_shipment():
    d = request.json

    # Compute totals from items
    items      = d.get("items", [])
    containers = d.get("containers", [])
    total_net  = sum(c.get("net_weight",   0) for c in containers)
    total_gross= sum(c.get("gross_weight", 0) for c in containers)
    fob_usd    = sum(i.get("total_usd",    0) for i in items)

    sid = execute(
        """INSERT INTO shipment (
            invoice_no, invoice_date, export_ref_no, export_ref_date,
            consigner_id, buyer_id, notify_party_id, manufacturer_id,
            pre_carriage, place_of_receipt, port_of_loading, port_of_discharge,
            final_destination, country_of_origin, country_of_destination,
            payment_terms, nature_of_contract, no_of_containers,
            currency, exchange_rate, fob_value_usd, insurance_usd,
            sea_freight_usd, discount_usd, igst_rate,
            permission_no, permission_date, permission_expiry, issuing_authority, bin_no,
            rodtep_claim, dbk_claim, total_net_weight, total_gross_weight, status
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            d["invoice_no"], d["invoice_date"], d.get("export_ref_no"), d.get("export_ref_date"),
            d["consigner_id"], d["buyer_id"], d.get("notify_party_id"), d.get("manufacturer_id"),
            d.get("pre_carriage","ROAD"), d.get("place_of_receipt",""), d.get("port_of_loading",""),
            d.get("port_of_discharge",""), d.get("final_destination",""),
            d.get("country_of_origin","INDIA"), d.get("country_of_destination",""),
            d.get("payment_terms",""), d.get("nature_of_contract",""), d.get("no_of_containers",""),
            d.get("currency","USD"), d.get("exchange_rate",1), fob_usd,
            d.get("insurance_usd",0), d.get("sea_freight_usd",0), d.get("discount_usd",0),
            d.get("igst_rate",18),
            d.get("permission_no",""), d.get("permission_date"), d.get("permission_expiry",""),
            d.get("issuing_authority",""), d.get("bin_no",""),
            1 if d.get("rodtep_claim",True) else 0,
            1 if d.get("dbk_claim",True) else 0,
            total_net, total_gross, d.get("status","draft")
        )
    )

    # Items
    for item in items:
        execute(
            """INSERT INTO shipment_item
               (shipment_id,sr_no,product_id,description,hsn_code,pallets,boxes,sqm,unit,rate_usd,total_usd)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, item["sr_no"], item.get("product_id"), item.get("description",""),
             item.get("hsn_code",""), item.get("pallets",0), item.get("boxes",0),
             item.get("sqm",0), item.get("unit","SQM"), item.get("rate_usd",0), item.get("total_usd",0))
        )

    # Containers
    for c in containers:
        execute(
            """INSERT INTO container
               (shipment_id,seq_no,container_no,line_seal_no,rfid_seal_no,excise_seal_no,pallets,boxes,net_weight,gross_weight)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, c["seq_no"], c.get("container_no",""), c.get("line_seal_no",""),
             c.get("rfid_seal_no",""), c.get("excise_seal_no",""),
             c.get("pallets",0), c.get("boxes",0), c.get("net_weight",0), c.get("gross_weight",0))
        )

    # Supplier invoices
    for si in d.get("supplier_invoices", []):
        execute(
            """INSERT INTO supplier_invoice
               (shipment_id,supplier_name,supplier_gstin,supplier_invoice_no,invoice_value_usd,invoice_value_inr,lut_no,igst_amount)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, si.get("supplier_name",""), si.get("supplier_gstin",""),
             si.get("supplier_invoice_no",""), si.get("invoice_value_usd",0),
             si.get("invoice_value_inr",0), si.get("lut_no",""), si.get("igst_amount",0))
        )

    return jsonify({"id": sid, "message": "Shipment created"}), 201


@app.route("/api/shipments/<int:sid>", methods=["PUT"])
def update_shipment(sid):
    d = request.json
    fob_usd     = sum(i.get("total_usd",0) for i in d.get("items",[]))
    containers  = d.get("containers", [])
    total_net   = sum(c.get("net_weight",  0) for c in containers)
    total_gross = sum(c.get("gross_weight",0) for c in containers)

    execute(
        """UPDATE shipment SET
            invoice_no=%s, invoice_date=%s, export_ref_no=%s, export_ref_date=%s,
            buyer_id=%s, notify_party_id=%s, manufacturer_id=%s,
            pre_carriage=%s, place_of_receipt=%s, port_of_loading=%s, port_of_discharge=%s,
            final_destination=%s, country_of_destination=%s,
            payment_terms=%s, nature_of_contract=%s, no_of_containers=%s,
            currency=%s, exchange_rate=%s, fob_value_usd=%s,
            insurance_usd=%s, sea_freight_usd=%s, discount_usd=%s, igst_rate=%s,
            permission_no=%s, permission_date=%s, permission_expiry=%s, issuing_authority=%s, bin_no=%s,
            total_net_weight=%s, total_gross_weight=%s, status=%s
           WHERE id=%s""",
        (
            d["invoice_no"], d["invoice_date"], d.get("export_ref_no"), d.get("export_ref_date"),
            d["buyer_id"], d.get("notify_party_id"), d.get("manufacturer_id"),
            d.get("pre_carriage","ROAD"), d.get("place_of_receipt",""), d.get("port_of_loading",""),
            d.get("port_of_discharge",""), d.get("final_destination",""), d.get("country_of_destination",""),
            d.get("payment_terms",""), d.get("nature_of_contract",""), d.get("no_of_containers",""),
            d.get("currency","USD"), d.get("exchange_rate",1), fob_usd,
            d.get("insurance_usd",0), d.get("sea_freight_usd",0), d.get("discount_usd",0), d.get("igst_rate",18),
            d.get("permission_no",""), d.get("permission_date"), d.get("permission_expiry",""),
            d.get("issuing_authority",""), d.get("bin_no",""),
            total_net, total_gross, d.get("status","draft"), sid
        )
    )
    # Re-insert related rows
    execute("DELETE FROM shipment_item WHERE shipment_id=%s", (sid,))
    execute("DELETE FROM container WHERE shipment_id=%s", (sid,))
    execute("DELETE FROM supplier_invoice WHERE shipment_id=%s", (sid,))

    for item in d.get("items",[]):
        execute(
            """INSERT INTO shipment_item
               (shipment_id,sr_no,product_id,description,hsn_code,pallets,boxes,sqm,unit,rate_usd,total_usd)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, item["sr_no"], item.get("product_id"), item.get("description",""),
             item.get("hsn_code",""), item.get("pallets",0), item.get("boxes",0),
             item.get("sqm",0), item.get("unit","SQM"), item.get("rate_usd",0), item.get("total_usd",0))
        )
    for c in containers:
        execute(
            """INSERT INTO container
               (shipment_id,seq_no,container_no,line_seal_no,rfid_seal_no,excise_seal_no,pallets,boxes,net_weight,gross_weight)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, c["seq_no"], c.get("container_no",""), c.get("line_seal_no",""),
             c.get("rfid_seal_no",""), c.get("excise_seal_no",""),
             c.get("pallets",0), c.get("boxes",0), c.get("net_weight",0), c.get("gross_weight",0))
        )
    for si in d.get("supplier_invoices",[]):
        execute(
            """INSERT INTO supplier_invoice
               (shipment_id,supplier_name,supplier_gstin,supplier_invoice_no,invoice_value_usd,invoice_value_inr,lut_no,igst_amount)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (sid, si.get("supplier_name",""), si.get("supplier_gstin",""),
             si.get("supplier_invoice_no",""), si.get("invoice_value_usd",0),
             si.get("invoice_value_inr",0), si.get("lut_no",""), si.get("igst_amount",0))
        )
    return jsonify({"message": "Updated"})


@app.route("/api/shipments/<int:sid>", methods=["DELETE"])
def delete_shipment(sid):
    execute("DELETE FROM shipment WHERE id=%s", (sid,))
    return jsonify({"message": "Deleted"})


# ════════════════════════════════════════════════════════════════
# DOCUMENT GENERATION  (returns JSON for the HTML template to use)
# ════════════════════════════════════════════════════════════════
def build_doc_data(sid):
    """Build a complete dict suitable for document rendering."""
    s = query("SELECT * FROM shipment WHERE id=%s", (sid,), fetchone=True)
    if not s:
        return None
    s["items"]             = query("SELECT * FROM shipment_item WHERE shipment_id=%s ORDER BY sr_no", (sid,))
    s["containers"]        = query("SELECT * FROM container WHERE shipment_id=%s ORDER BY seq_no", (sid,))
    s["supplier_invoices"] = query("SELECT * FROM supplier_invoice WHERE shipment_id=%s", (sid,))
    s["buyer"]             = query("SELECT * FROM buyer WHERE id=%s",      (s["buyer_id"],),      fetchone=True)
    s["consigner"]         = query("SELECT * FROM consigner WHERE id=%s",  (s["consigner_id"],),  fetchone=True)
    if s.get("notify_party_id"):
        s["notify_party"]  = query("SELECT * FROM notify_party WHERE id=%s", (s["notify_party_id"],), fetchone=True)
    if s.get("manufacturer_id"):
        s["manufacturer"]  = query("SELECT * FROM manufacturer WHERE id=%s", (s["manufacturer_id"],), fetchone=True)

    # Computed financials
    fob_usd  = float(s["fob_value_usd"] or 0)
    exr      = float(s["exchange_rate"]  or 1)
    igst_pct = float(s["igst_rate"]      or 18)
    fob_inr  = round(fob_usd * exr, 2)
    igst_inr = round(fob_inr * igst_pct / 100, 2)
    s["fob_value_inr"]  = fob_inr
    s["igst_amount_inr"]= igst_inr
    s["cif_value_inr"]  = fob_inr  # extend for insurance/freight if needed

    # Total qty
    s["total_pallets"] = sum(i.get("pallets",0) for i in s["items"])
    s["total_boxes"]   = sum(i.get("boxes",  0) for i in s["items"])
    s["total_sqm"]     = sum(float(i.get("sqm",0)) for i in s["items"])

    return s


@app.route("/api/shipments/<int:sid>/export-invoice")
def export_invoice(sid):
    data = build_doc_data(sid)
    if not data:
        return jsonify({"error": "Not found"}), 404
    return jsonify(json.loads(json.dumps(data, default=serial)))


@app.route("/api/shipments/<int:sid>/packing-list")
def packing_list(sid):
    data = build_doc_data(sid)
    if not data:
        return jsonify({"error": "Not found"}), 404
    return jsonify(json.loads(json.dumps(data, default=serial)))


@app.route("/api/shipments/<int:sid>/tax-invoice")
def tax_invoice(sid):
    data = build_doc_data(sid)
    if not data:
        return jsonify({"error": "Not found"}), 404
    return jsonify(json.loads(json.dumps(data, default=serial)))


# ════════════════════════════════════════════════════════════════
# SEED — import EXP/015/25-26 from the uploaded PDFs
# ════════════════════════════════════════════════════════════════
@app.route("/api/seed", methods=["POST"])
def seed():
    """Insert the sample shipment EXP/015/25-26 into the DB."""
    # Check if already exists
    existing = query("SELECT id FROM shipment WHERE invoice_no='EXP/015/25-26'", fetchone=True)
    if existing:
        return jsonify({"message": "Already seeded", "id": existing["id"]})

    sid = execute(
        """INSERT INTO shipment (
            invoice_no, invoice_date, export_ref_no, export_ref_date,
            consigner_id, buyer_id, notify_party_id, manufacturer_id,
            pre_carriage, place_of_receipt, port_of_loading, port_of_discharge,
            final_destination, country_of_origin, country_of_destination,
            payment_terms, nature_of_contract, no_of_containers,
            currency, exchange_rate, fob_value_usd,
            igst_rate, permission_no, permission_date, permission_expiry,
            issuing_authority, bin_no, rodtep_claim, dbk_claim,
            total_net_weight, total_gross_weight, status
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (
            'EXP/015/25-26','2026-03-28','AAEXPI2027022601','2026-02-27',
            1,1,1,1,
            'ROAD','MORBI [RAJKOT]','MUNDRA - INDIA','BEIRA - MOZAMBIQUE',
            'BEIRA - MOZAMBIQUE','INDIA','MOZAMBIQUE',
            '40% Advance & Remain Before Delivery','FOB - MUNDRA - INDIA','2 X 20FT FCL',
            'USD',92.55,16773.12,
            18,'3137/CCP/JMR/2024-25','2025-01-23','ONE TIME',
            'OFFICE OF THE COMMISSIONER OF CUSTOMS (PREV.), "SEEMA SHULK BHAVAN", JAMNAGAR-RAJKOT HIGHWAY, NEAR VICTORIA BRIDGE, JAMNAGAR-361001',
            'AABFO8212BFT001',1,1,
            54656.00,55776.00,'finalized'
        )
    )
    execute(
        """INSERT INTO shipment_item (shipment_id,sr_no,product_id,description,hsn_code,pallets,boxes,sqm,unit,rate_usd,total_usd)
           VALUES (%s,1,1,'600 x 600 mm x 20mm [2 Pcs = 0.72 SQM]','69072100',56,1792,1290.24,'SQM',13.00,16773.12)""",
        (sid,)
    )
    execute(
        """INSERT INTO container (shipment_id,seq_no,container_no,line_seal_no,rfid_seal_no,pallets,boxes,net_weight,gross_weight)
           VALUES (%s,1,'FCIU4505752','LG00464656','WIND02687423',28,896,27328.00,27888.00)""",
        (sid,)
    )
    execute(
        """INSERT INTO container (shipment_id,seq_no,container_no,line_seal_no,rfid_seal_no,pallets,boxes,net_weight,gross_weight)
           VALUES (%s,2,'GLDU5494587','LG00464670','WIND02704280',28,896,27328.00,27888.00)""",
        (sid,)
    )
    execute(
        """INSERT INTO supplier_invoice (shipment_id,invoice_value_usd,invoice_value_inr,igst_amount)
           VALUES (%s,16773.12,1552352.26,279423.41)""",
        (sid,)
    )
    return jsonify({"message": "Seeded", "id": sid}), 201


if __name__ == "__main__":
    app.run(debug=True, port=5000)
