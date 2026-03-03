#!/usr/bin/env python3
"""Add a column to a fields-missing CSV listing which required fields are missing. Product-aware: ucaas does not require controlone_*; controlone does not require ucaas_primary_tenant_id."""

import argparse
import csv
from pathlib import Path

ALL_FIELD_NAMES = [
    "product",
    "ucaas_partner_id",
    "controlone_partner_id",
    "ucaas_primary_tenant_id",
    "controlone_primary_tenant_id",
    "staxbill_id",
    "hubspot_company_id",
    "root_admin_email",
]

def required_fields_for_product(product):
    """Return field names required for this product type (same logic as build_migration_csv)."""
    p = (product or "").strip().lower()
    if p == "ucaas":
        return ["product", "ucaas_partner_id", "ucaas_primary_tenant_id", "staxbill_id", "hubspot_company_id", "root_admin_email"]
    if p == "controlone":
        return ["product", "ucaas_partner_id", "controlone_partner_id", "controlone_primary_tenant_id", "staxbill_id", "hubspot_company_id", "root_admin_email"]
    # both or empty: require all
    return list(ALL_FIELD_NAMES)

def strip(s):
    return (s or "").strip()

def main():
    parser = argparse.ArgumentParser(description="Add missing_fields explanation to a fields-missing CSV.")
    parser.add_argument("file", help="Path to *-fields-missing.csv (e.g. 03-04-2026-fields-missing.csv)")
    args = parser.parse_args()
    path = Path(args.file)
    if not path.exists():
        raise SystemExit(f"File not found: {path}")

    out_path = path.parent / (path.stem + "-explained.csv")

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        col_index = {h: i for i, h in enumerate(header)}
        rows = list(reader)

    product_idx = col_index.get("product", 0)
    new_header = header + ["missing_fields"]
    out_rows = []
    for row in rows:
        product = row[product_idx] if product_idx < len(row) else ""
        required = required_fields_for_product(product)
        missing = []
        for field in required:
            idx = col_index.get(field)
            if idx is not None and idx < len(row) and not strip(row[idx]):
                missing.append(field)
        row_out = row + ["; ".join(missing) if missing else ""]
        out_rows.append(row_out)

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(new_header)
        writer.writerows(out_rows)

    print(f"Wrote {len(out_rows)} rows to {out_path}")

if __name__ == "__main__":
    main()
