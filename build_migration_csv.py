#!/usr/bin/env python3
"""Filter master migration CSV by date, map to output format. Split complete vs fields-missing."""
import argparse
import csv
from pathlib import Path

BASE_DIR = Path("/Users/kunni/Dev/The20DataGen")
MASTER = BASE_DIR / "_The20_ Partners - Unity Master Migration.csv"

# Output columns (same order as csv_outputformat.csv) - no flag
OUT_HEADER = [
    "product",
    "ucaas_partner_id",
    "controlone_partner_id",
    "ucaas_primary_tenant_id",
    "controlone_primary_tenant_id",
    "staxbill_id",
    "hubspot_company_id",
    "root_admin_email",
    "partner_root_admin_first_name",
    "partner_root_admin_last_name",
]

# Column indices: 0=product, 1=ucaas_partner_id, 2=controlone_partner_id, 3=ucaas_primary_tenant_id,
# 4=controlone_primary_tenant_id, 5=staxbill_id, 6=hubspot_company_id, 7=root_admin_email
# First/last name (8,9) are optional.
# When product is ucaas: controlone_partner_id and controlone_primary_tenant_id are not required.
# When product is controlone: ucaas_primary_tenant_id is not required.
# When product is both: all of the above are required.

def strip(s):
    return (s or "").strip()

def derive_product(flag, uc, controlone, ucaas_tenant, controlone_tenant, staxbill_id="", controlone_partner_id=""):
    """Map to product (both, ucaas, controlone). Prefer C1 data presence over ControlOne Y/N.
    - Use 'both' when they have C1 (staxbill_id / controlone_primary_tenant_id / controlone_partner_id).
    - Use 'ucaas' when it's just UC and they don't have those C1 indicators.
    """
    # C1 presence = any of these populated (not everyone has ControlOne checkbox, so use data)
    has_c1_data = bool(strip(staxbill_id) or strip(controlone_tenant) or strip(controlone_partner_id))
    has_ucaas_data = bool(strip(ucaas_tenant))

    if has_c1_data:
        return "both"  # safe to run both; UC path won't break if nothing to migrate
    if has_ucaas_data:
        return "ucaas"  # just UC, no C1 indicators

    # Fallback when IDs are missing: use flag or UC/ControlOne columns
    if strip(flag):
        f = strip(flag).lower()
        if f == "both":
            return "both"
        if f == "uc":
            return "ucaas"
        if f == "c1":
            return "controlone"
    has_uc = strip(uc) and strip(uc).upper() == "Y"
    has_c1 = strip(controlone) and strip(controlone).upper() == "Y"
    if has_uc and has_c1:
        return "both"
    if has_uc:
        return "ucaas"
    if has_c1:
        return "controlone"
    return ""

def required_indices_for_product(product):
    """Return column indices that are required for this product type."""
    # Always: product, ucaas_partner_id, staxbill_id, hubspot_company_id, root_admin_email
    base = (0, 1, 5, 6, 7)
    p = strip(product).lower()
    if p == "ucaas":
        return base + (3,)  # + ucaas_primary_tenant_id; controlone fields not required
    if p == "controlone":
        return base + (2, 4)  # + controlone_partner_id, controlone_primary_tenant_id
    # both or empty/unknown: require all
    return (0, 1, 2, 3, 4, 5, 6, 7)

def has_required_fields(row_out):
    """True if all required fields for this row's product type are populated."""
    indices = required_indices_for_product(row_out[0])
    for i in indices:
        if not strip(row_out[i]):
            return False
    return True

def main():
    parser = argparse.ArgumentParser(description="Build migration CSV for a given date.")
    parser.add_argument("date", help="Migration date in MM/DD/YYYY (e.g. 03/04/2026)")
    args = parser.parse_args()
    target_date = strip(args.date)
    # Filename: 03/04/2026 -> 03-04-2026
    file_slug = target_date.replace("/", "-")
    output = BASE_DIR / f"{file_slug}.csv"
    output_missing = BASE_DIR / f"{file_slug}-fields-missing.csv"

    with open(MASTER, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        idx = {h: i for i, h in enumerate(header)}
        mig_date_i = idx["Migration Date"]
        flag_i = idx["Flag Has UC or C1"]
        uc_i = idx["UC"]
        co_i = idx["ControlOne"]
        controlone_id_i = idx["controlone_partner_id"]
        ucaas_tenant_i = idx["ucaas_primary_tenant_id"]
        controlone_tenant_i = idx["controlone_primary_tenant_id"]
        staxbill_i = idx["staxbill_id"]
        hubspot_i = idx["hubspot_company_id"]
        email_i = idx["root_admin_email"]
        first_i = idx["partner_root_admin_first_name"]
        last_i = idx["partner_root_admin_last_name"]
        ucaas_id_cols = [i for i, h in enumerate(header) if h == "ucaas_partner_id"]
        ucaas_id_i = ucaas_id_cols[0]

        rows_date = [r for r in reader if strip(r[mig_date_i]) == target_date]

    complete = []
    missing = []
    for r in rows_date:
        def get(i):
            return r[i] if i < len(r) else ""

        product = derive_product(
            get(flag_i), get(uc_i), get(co_i),
            get(ucaas_tenant_i), get(controlone_tenant_i),
            get(staxbill_i), get(controlone_id_i),
        )
        row_out = [
            product,
            strip(get(ucaas_id_i)),
            strip(get(controlone_id_i)),
            strip(get(ucaas_tenant_i)),
            strip(get(controlone_tenant_i)),
            strip(get(staxbill_i)),
            strip(get(hubspot_i)),
            strip(get(email_i)),
            strip(get(first_i)),
            strip(get(last_i)),
        ]
        if has_required_fields(row_out):
            complete.append(row_out)
        else:
            missing.append(row_out)

    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(OUT_HEADER)
        writer.writerows(complete)

    with open(output_missing, "w", newline="", encoding="utf-8") as g:
        writer = csv.writer(g)
        writer.writerow(OUT_HEADER)
        writer.writerows(missing)

    print(f"Wrote {len(complete)} rows to {output}")
    print(f"Wrote {len(missing)} rows to {output_missing}")

if __name__ == "__main__":
    main()
