-- ============================================================
-- AAYU EXIM - Export Documents Database Schema
-- ============================================================

CREATE DATABASE IF NOT EXISTS aayu_exim CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE aayu_exim;

-- ------------------------------------------------------------
-- 1. CONSIGNER (your company - mostly static, but editable)
-- ------------------------------------------------------------
CREATE TABLE consigner (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(100) NOT NULL,
    address_line1   VARCHAR(200),
    address_line2   VARCHAR(200),
    city            VARCHAR(50),
    pincode         VARCHAR(10),
    state           VARCHAR(50),
    country         VARCHAR(50) DEFAULT 'INDIA',
    email           VARCHAR(100),
    mobile          VARCHAR(20),
    gstin           VARCHAR(20),
    pan             VARCHAR(20),
    iec             VARCHAR(20),
    iec_authority   VARCHAR(100),
    bank_name       VARCHAR(100),
    bank_address    VARCHAR(300),
    account_no      VARCHAR(30),
    swift_code      VARCHAR(20),
    is_active       TINYINT(1) DEFAULT 1,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Default AAYU EXIM entry
INSERT INTO consigner (
    company_name, address_line1, address_line2, city, pincode, state, country,
    email, mobile, gstin, pan, iec, iec_authority,
    bank_name, bank_address, account_no, swift_code
) VALUES (
    'AAYU EXIM',
    'SHOP NO-8, PARSHWANATH COMPLEX-3',
    '8-A NATIONAL HIGHWAY, OPP. KUBER CINEMA',
    'MORBI', '363642', 'GUJARAT', 'INDIA',
    'INFO@AAYUEXIM.COM', '+91-98795-84347',
    '24AABFO8212B1ZV', 'AABFO8212B', '2413009949', 'JT.DGFT RAJKOT',
    'ICICI BANK LIMITED',
    '4,5,6, MAHENDRANAGAR CHAUKDI, HALVAD ROAD, MORVI – 363642 (GUJARAT) INDIA',
    '362405500950', 'ICICINBBCTS'
);

-- ------------------------------------------------------------
-- 2. BUYERS / CONSIGNEES
-- ------------------------------------------------------------
CREATE TABLE buyer (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(200) NOT NULL,
    address_line1   VARCHAR(200),
    address_line2   VARCHAR(200),
    city            VARCHAR(100),
    country         VARCHAR(100),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Default buyers from the invoices
INSERT INTO buyer (company_name, address_line1, address_line2, city, country) VALUES
('ROBUST INTERNATIONAL LIMITADA',
 'AV./ RUA ESTARDA NACIONAL, BAIRRO 220 BAIRRO MATADOURO',
 'No 6, CIDADE DA BEIRA, SOFALA', 'BEIRA', 'MOZAMBIQUE');

-- ------------------------------------------------------------
-- 3. NOTIFY PARTIES
-- ------------------------------------------------------------
CREATE TABLE notify_party (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(200) NOT NULL,
    address_line1   VARCHAR(200),
    address_line2   VARCHAR(200),
    city            VARCHAR(100),
    country         VARCHAR(100),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO notify_party (company_name, address_line1, address_line2, city, country) VALUES
('ROBUST INTERNATIONAL PTE LTD',
 'TRIPLEONE SOMERSET, #09-17, SOMERSET ROAD',
 'SINGAPORE 238164', 'SINGAPORE', 'SINGAPORE');

-- ------------------------------------------------------------
-- 4. MANUFACTURERS (for self-sealing annexure)
-- ------------------------------------------------------------
CREATE TABLE manufacturer (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    company_name    VARCHAR(200) NOT NULL,
    address         VARCHAR(500),
    city            VARCHAR(100),
    state           VARCHAR(50),
    pincode         VARCHAR(10),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO manufacturer (company_name, address, city, state, pincode) VALUES
('ALIVE GRANITO LLP',
 'SURVEY NO. 562P1 AND 563, KHOKHRA HANUMAN ROAD, AT-BELA RANGPAR',
 'MORBI', 'GUJARAT', '363642');

-- ------------------------------------------------------------
-- 5. PRODUCTS / GOODS CATALOG
-- ------------------------------------------------------------
CREATE TABLE product (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    description     VARCHAR(300) NOT NULL,
    hsn_code        VARCHAR(20),
    unit            VARCHAR(20) DEFAULT 'SQM',  -- SQM, PCS, PKT, etc.
    pcs_per_box     INT,
    sqm_per_box     DECIMAL(10,4),
    net_weight_per_box DECIMAL(10,3),           -- kg
    gross_weight_per_box DECIMAL(10,3),         -- kg
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO product (description, hsn_code, unit, pcs_per_box, sqm_per_box, net_weight_per_box, gross_weight_per_box) VALUES
('600 x 600 mm x 20mm Ceramic Glazed Vitrified Tiles [2 Pcs = 0.72 SQM]',
 '69072100', 'SQM', 2, 0.72, 30.500, 31.125);

-- ------------------------------------------------------------
-- 6. SHIPMENTS (core table — one row per invoice)
-- ------------------------------------------------------------
CREATE TABLE shipment (
    id                  INT AUTO_INCREMENT PRIMARY KEY,
    invoice_no          VARCHAR(50) NOT NULL UNIQUE,
    invoice_date        DATE NOT NULL,
    export_ref_no       VARCHAR(50),
    export_ref_date     DATE,

    -- Parties
    consigner_id        INT NOT NULL REFERENCES consigner(id),
    buyer_id            INT NOT NULL REFERENCES buyer(id),
    notify_party_id     INT REFERENCES notify_party(id),
    manufacturer_id     INT REFERENCES manufacturer(id),

    -- Logistics
    pre_carriage        VARCHAR(50) DEFAULT 'ROAD',
    place_of_receipt    VARCHAR(100),
    port_of_loading     VARCHAR(100),
    port_of_discharge   VARCHAR(100),
    final_destination   VARCHAR(100),
    country_of_origin   VARCHAR(50) DEFAULT 'INDIA',
    country_of_destination VARCHAR(50),

    -- Contract
    payment_terms       VARCHAR(200),
    nature_of_contract  VARCHAR(100),       -- e.g. FOB - MUNDRA - INDIA
    no_of_containers    VARCHAR(50),        -- e.g. 2 X 20FT FCL

    -- Financials
    currency            VARCHAR(5) DEFAULT 'USD',
    exchange_rate       DECIMAL(10,4),
    fob_value_usd       DECIMAL(15,2),
    insurance_usd       DECIMAL(15,2) DEFAULT 0,
    sea_freight_usd     DECIMAL(15,2) DEFAULT 0,
    discount_usd        DECIMAL(15,2) DEFAULT 0,
    igst_rate           DECIMAL(5,2) DEFAULT 18.00,

    -- Customs / Self-sealing
    permission_no       VARCHAR(100),
    permission_date     DATE,
    permission_expiry   VARCHAR(50),
    issuing_authority   VARCHAR(500),
    bin_no              VARCHAR(50),

    -- Scheme declarations
    rodtep_claim        TINYINT(1) DEFAULT 1,
    dbk_claim           TINYINT(1) DEFAULT 1,

    -- Weights (auto-computed but stored for reference)
    total_net_weight    DECIMAL(12,3),
    total_gross_weight  DECIMAL(12,3),

    status              ENUM('draft','finalized','shipped') DEFAULT 'draft',
    created_at          DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at          DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- 7. SHIPMENT LINE ITEMS (goods on the invoice)
-- ------------------------------------------------------------
CREATE TABLE shipment_item (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    shipment_id     INT NOT NULL REFERENCES shipment(id) ON DELETE CASCADE,
    sr_no           INT NOT NULL,
    product_id      INT REFERENCES product(id),

    -- Override description if different from catalog
    description     VARCHAR(300),
    hsn_code        VARCHAR(20),

    -- Quantities
    pallets         INT DEFAULT 0,
    boxes           INT DEFAULT 0,
    sqm             DECIMAL(12,4),
    unit            VARCHAR(20) DEFAULT 'SQM',

    -- Pricing
    rate_usd        DECIMAL(15,4),
    total_usd       DECIMAL(15,2),

    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- 8. CONTAINERS (one row per container in a shipment)
-- ------------------------------------------------------------
CREATE TABLE container (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    shipment_id     INT NOT NULL REFERENCES shipment(id) ON DELETE CASCADE,
    seq_no          INT NOT NULL,           -- 1, 2, 3...
    container_no    VARCHAR(30),
    line_seal_no    VARCHAR(30),
    rfid_seal_no    VARCHAR(30),
    excise_seal_no  VARCHAR(30),

    -- Per-container qty
    pallets         INT DEFAULT 0,
    boxes           INT DEFAULT 0,
    net_weight      DECIMAL(12,3),
    gross_weight    DECIMAL(12,3),

    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- 9. SUPPLIER INVOICES (purchase side, linked to shipment)
-- ------------------------------------------------------------
CREATE TABLE supplier_invoice (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    shipment_id     INT NOT NULL REFERENCES shipment(id) ON DELETE CASCADE,
    supplier_name   VARCHAR(200),
    supplier_gstin  VARCHAR(20),
    supplier_invoice_no VARCHAR(50),
    invoice_value_usd   DECIMAL(15,2),
    invoice_value_inr   DECIMAL(15,2),
    lut_no          VARCHAR(50),
    igst_amount     DECIMAL(15,2),
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------
-- VIEWS for easy document generation
-- ------------------------------------------------------------

CREATE OR REPLACE VIEW v_shipment_summary AS
SELECT
    s.id,
    s.invoice_no,
    s.invoice_date,
    s.export_ref_no,
    s.export_ref_date,
    s.status,
    c.company_name      AS consigner_name,
    b.company_name      AS buyer_name,
    b.country           AS destination_country,
    s.port_of_loading,
    s.port_of_discharge,
    s.no_of_containers,
    s.fob_value_usd,
    s.exchange_rate,
    ROUND(s.fob_value_usd * s.exchange_rate, 2) AS fob_value_inr,
    ROUND(s.fob_value_usd * s.exchange_rate * s.igst_rate / 100, 2) AS igst_amount_inr,
    s.total_gross_weight,
    s.created_at
FROM shipment s
JOIN consigner c ON s.consigner_id = c.id
JOIN buyer b ON s.buyer_id = b.id;
