#!/usr/bin/env python3
"""
German Tax Return Calculator 2025
Mojtaba Niazi — Full Calculation from Bank Statements + Lohnsteuerbescheinigung
All deductible amounts derived live from statement files; invoiced equipment hardcoded.
"""

import pandas as pd
from pathlib import Path

# ─── LOHNSTEUERBESCHEINIGUNG (Lucid Genomics GmbH) ─────────────────────────
GROSS_INCOME       = 72999.96   # Line 3: Bruttoarbeitslohn
LOHNSTEUER_PAID    = 8017.92    # Line 4: Einbehaltene Lohnsteuer
SOLI_PAID          = 0.00       # Line 5: Solidaritätszuschlag
KIRCHENSTEUER_PAID = 0.00       # Line 6: Kirchensteuer
TAX_CLASS          = 3          # Steuerklasse 3 → Splitting applies

# Social security contributions (from Lohnsteuerbescheinigung)
RV_EMPLOYEE  = 6789.00   # Line 23a: Rentenversicherung (Arbeitnehmer)
RV_EMPLOYER  = 6789.00   # Line 22a: Rentenversicherung (Arbeitgeber)
KV_EMPLOYEE  = 5639.28   # Line 25:  Krankenversicherung
PV_EMPLOYEE  = 1587.60   # Line 26:  Pflegeversicherung
ALV_EMPLOYEE = 948.96    # Line 27:  Arbeitslosenversicherung

# ─── CONSTANTS ──────────────────────────────────────────────────────────────
GRUNDFREIBETRAG          = 12096   # §32a EStG 2025
ARBEITNEHMER_PAUSCHBETRAG = 1230   # Standard employee flat rate
HOMEOFFICE_PAUSCHALE_MAX  = 1260   # 210 days × €6

# iPhone work-use split (BMF 2021: smartphones = 1-yr useful life)
IPHONE_WORK_PCT = 0.50

# ─── INVOICED WORK EQUIPMENT (Arbeitsmittel) ───────────────────────────────
# These come from invoices (PDFs), not bank statements.
# Computers have 1-year AFA since BMF 26.02.2021 → 100% deductible.
WORK_EQUIPMENT = {
    "Standing Desk (FEZIBO)      invoice.pdf          19.02.2025":          79.99,
    "Laser Printer (PANTUM)      invoice_printer.pdf  24.03.2025":         109.90,
    "Monitor Stand (BONTEC)      invoice_zirmonitor.pdf 26.04.2025":        15.38,
    "LAN Cable CAT7 (KabelDirekt) invoice_cable.pdf   26.04.2025":          12.59,
    "Monitor Arm (HUANUO)        invoice_paye.pdf     08.08.2025":          26.98,
    "Ergonomic Chair (Daccormax) invoice_chair.pdf    08.08.2025":          84.14,
    "Bluetooth KB+Mouse (UGREEN) invocie_keyboard.pdf 08.08.2025":          29.99,
    'MacBook Air M4 13" (Apple)  invoioce_laptop.pdf  09.12.2025':        1222.00,
}

# ─── BANK STATEMENT LOADERS ─────────────────────────────────────────────────
def load_revolut_main(data_dir):
    """Load primary Revolut (en-us) statement"""
    path = next(Path(data_dir).glob("*en-us*.csv"))
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    df = df[df["State"] == "COMPLETED"].copy()
    return df

def load_revolut_second(data_dir):
    """Load secondary Revolut (en) statement"""
    path = next(Path(data_dir).glob("*_en_*.csv"))
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    df = df[df["State"] == "COMPLETED"].copy()
    return df

def load_n26(data_dir):
    """Load N26 statement (different column layout from Revolut)"""
    path = Path(data_dir) / "n26_statements.csv"
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df = df.rename(columns={"Amount (EUR)": "Amount"})
    df["Amount"] = pd.to_numeric(df["Amount"], errors="coerce")
    return df

# ─── TRANSACTION FINDERS ────────────────────────────────────────────────────
def revolut_txns(df, keyword, positive=False):
    """Return Revolut transactions matching keyword; negative by default."""
    sign = df["Amount"] > 0 if positive else df["Amount"] < 0
    mask = df["Description"].str.contains(keyword, na=False, case=False) & sign
    out = df.loc[mask, ["Completed Date", "Description", "Amount"]].copy()
    out = out.rename(columns={"Completed Date": "Date", "Description": "Details"})
    out["Amount"] = out["Amount"].abs()
    return out.reset_index(drop=True)

def n26_txns(df, partner_kw=None, ref_kw=None, positive=False):
    """Return N26 transactions matching partner and/or reference keyword."""
    sign = df["Amount"] > 0 if positive else df["Amount"] < 0
    mask = sign.copy()
    if partner_kw:
        mask &= df["Partner Name"].str.contains(partner_kw, na=False, case=False)
    if ref_kw:
        mask &= df["Payment Reference"].str.contains(ref_kw, na=False, case=False)
    out = df.loc[mask, ["Booking Date", "Partner Name", "Payment Reference", "Amount"]].copy()
    out = out.rename(columns={"Booking Date": "Date", "Partner Name": "Details", "Payment Reference": "Ref"})
    out["Amount"] = out["Amount"].abs()
    return out.reset_index(drop=True)

def txn_total(df):
    return round(df["Amount"].sum(), 2) if not df.empty else 0.0

# ─── TAX FORMULA §32a EStG 2025 ─────────────────────────────────────────────
def einkommensteuer_2025(zve: float) -> float:
    zve = max(0.0, round(zve))
    if zve <= 12096:
        return 0.0
    elif zve <= 17430:
        z = (zve - 12096) / 10000
        return round((922.98 * z + 1400) * z, 2)
    elif zve <= 68481:
        y = (zve - 17430) / 10000
        return round((181.19 * y + 2397) * y + 1025, 2)
    elif zve <= 277825:
        return round(0.42 * zve - 10636, 2)
    else:
        return round(0.45 * zve - 17671, 2)

def splitting_tarif(combined_zve: float) -> float:
    return round(einkommensteuer_2025(combined_zve / 2) * 2, 2)

def solidaritaetszuschlag(income_tax: float) -> float:
    lower, upper = 18130.0, 19523.0
    if income_tax <= lower:
        return 0.0
    elif income_tax <= upper:
        return round((income_tax - lower) * 0.119, 2)
    else:
        return round(income_tax * 0.055, 2)

# ─── VORSORGEAUFWENDUNGEN (§10 EStG) ────────────────────────────────────────
def vorsorgeaufwendungen():
    rv    = RV_EMPLOYEE
    kv_pv = KV_EMPLOYEE + PV_EMPLOYEE
    employer_kv_subsidy = KV_EMPLOYEE
    cap_3a = max(0.0, 1900.0 - employer_kv_subsidy)
    alv    = min(ALV_EMPLOYEE, cap_3a)   # = 0.00
    return rv, kv_pv, alv, rv + kv_pv + alv

# ─── MAIN CALCULATION ────────────────────────────────────────────────────────
def calculate(data_dir, scenario, hanieh_income=0.0):
    rev_main   = load_revolut_main(data_dir)
    rev_second = load_revolut_second(data_dir)
    n26        = load_n26(data_dir)

    # ── Household costs (Revolut main) ────────────────
    rent_txns  = revolut_txns(rev_main, "Preismeyer")
    elec_txns  = revolut_txns(rev_main, "eprimo")
    annual_rent        = txn_total(rent_txns)
    annual_electricity = txn_total(elec_txns)

    # BVG — main account only (one Deutschlandticket per person)
    bvg_txns   = revolut_txns(rev_main, r"Berliner Verkehrsbetriebe|BVG")
    annual_bvg = txn_total(bvg_txns)

    # ── Phone (Drillisch × 2 SIMs, 20% work) ──────────
    phone_txns  = revolut_txns(rev_main, "Drillisch")
    phone_total = txn_total(phone_txns)
    phone_work  = round(phone_total * 0.20, 2)

    # ── Professional subscriptions ─────────────────────
    # OpenAI: main Revolut only (second account has separate subscription,
    #         billed on different dates, likely Hanieh's — excluded)
    openai_txns  = revolut_txns(rev_main, "OpenAI")
    openai_total = txn_total(openai_txns)

    # Cursor: paid from main Revolut, reimbursed by Lucid via N26.
    # Reimbursements are treated as passing through gross salary → full gross deductible.
    cursor_paid_txns  = revolut_txns(rev_main, "Cursor")
    cursor_reimb_txns = n26_txns(n26, partner_kw="Lucid", ref_kw="Cursor", positive=True)
    cursor_gross      = txn_total(cursor_paid_txns)
    cursor_reimbursed = txn_total(cursor_reimb_txns)
    cursor_deductible = cursor_gross   # full amount claimed (reimbursements treated as taxable)

    # Barcelona bootcamp flights — reimbursed by Lucid via N26 → Reisekosten (Werbungskosten)
    barcelona_txns      = n26_txns(n26, partner_kw="Lucid", ref_kw="Barcelona|flight|bootcamp", positive=True)
    barcelona_deductible = txn_total(barcelona_txns)

    # ── Language courses (both Revolut accounts) ───────
    course_main_txns   = revolut_txns(rev_main,   r"Neue Schule|DeutschAkademie")
    course_second_txns = revolut_txns(rev_second, r"Neue Schule|DeutschAkademie")
    course_txns        = pd.concat([course_main_txns, course_second_txns], ignore_index=True)
    total_courses      = txn_total(course_txns)

    # ── Taxfix (N26) — 50% attributed to Anlage N ─────
    taxfix_txns  = n26_txns(n26, partner_kw="Taxfix")
    taxfix_total = txn_total(taxfix_txns)
    taxfix_wk    = round(taxfix_total * 0.50, 2)

    # ── iPhone via Zinia installments (N26) ───────────
    # Smartphone = computer under BMF 26.02.2021 → 1-year useful life
    # Mixed use: 50% work deduction
    iphone_txns        = n26_txns(n26, partner_kw="Zinia")
    iphone_zinia_total = txn_total(iphone_txns)
    iphone_deductible  = round(iphone_zinia_total * IPHONE_WORK_PCT, 2)

    # ── Invoiced work equipment ────────────────────────
    total_equipment = sum(WORK_EQUIPMENT.values())

    # ── Home office scenario ───────────────────────────
    if scenario == "homeoffice_pauschale":
        home_deduction      = HOMEOFFICE_PAUSCHALE_MAX
        home_label          = "Homeoffice-Pauschale (210 days × €6)"
        transport_deduction = annual_bvg
        transport_label     = "BVG public transport (commuting days)"
        arbeitszimmer_detail = None

    elif scenario.startswith("arbeitszimmer"):
        pct        = float(scenario.split("_")[1]) / 100
        prop_rent  = round(annual_rent * pct, 2)
        prop_elec  = round(annual_electricity * pct, 2)
        home_deduction = prop_rent + prop_elec
        home_label = f"Arbeitszimmer {pct*100:.0f}% (rent €{prop_rent:,.2f} + elec €{prop_elec:,.2f})"
        transport_deduction  = 0.0
        transport_label      = "(home = first workplace → no commuting deduction)"
        arbeitszimmer_detail = {"pct": pct, "rent": prop_rent, "elec": prop_elec}

    # ── Werbungskosten ─────────────────────────────────
    wk_items = {
        "Work Equipment (Arbeitsmittel – 8 invoices)":       total_equipment,
        "iPhone via Zinia (50% work, BMF 2021 1-yr rule)":   iphone_deductible,
        home_label:                                           home_deduction,
        "OpenAI ChatGPT Plus (Jan–Dec, work AI tool)":       openai_total,
        "Cursor IDE (full Jun–Dec, reimbursements in gross)": cursor_deductible,
        "Barcelona bootcamp flights (Reisekosten, N26)":      barcelona_deductible,
        "Taxfix tax prep (50% Anlage N portion)":             taxfix_wk,
        transport_label:                                      transport_deduction,
        "German Language Courses (Fortbildung)":              total_courses,
        "Phone work portion (20% of Drillisch bills)":        phone_work,
    }
    total_wk = sum(wk_items.values())
    used_wk  = max(total_wk, ARBEITNEHMER_PAUSCHBETRAG)

    # ── Einkünfte ──────────────────────────────────────
    einkuenfte = GROSS_INCOME - used_wk

    # ── Sonderausgaben ─────────────────────────────────
    rv, kv_pv, alv, total_sa = vorsorgeaufwendungen()

    # ── zvE ────────────────────────────────────────────
    zve_mojtaba  = max(0.0, einkuenfte - total_sa)
    zve_combined = max(0.0, zve_mojtaba + hanieh_income)

    # ── Tax ────────────────────────────────────────────
    est       = splitting_tarif(zve_combined)
    soli      = solidaritaetszuschlag(est)
    total_due = est + soli
    refund    = LOHNSTEUER_PAID + SOLI_PAID - total_due

    return {
        "scenario":             scenario,
        # raw totals
        "annual_rent":          annual_rent,
        "annual_electricity":   annual_electricity,
        "annual_bvg":           annual_bvg,
        "phone_total":          phone_total,
        "openai_total":         openai_total,
        "cursor_gross":         cursor_gross,
        "cursor_reimbursed":    cursor_reimbursed,
        "cursor_deductible":    cursor_deductible,
        "barcelona_deductible": barcelona_deductible,
        "total_courses":        total_courses,
        "taxfix_total":         taxfix_total,
        "taxfix_wk":            taxfix_wk,
        "iphone_zinia_total":   iphone_zinia_total,
        "iphone_deductible":    iphone_deductible,
        # transaction DataFrames for detailed output
        "rent_txns":            rent_txns,
        "elec_txns":            elec_txns,
        "bvg_txns":             bvg_txns,
        "phone_txns":           phone_txns,
        "openai_txns":          openai_txns,
        "cursor_paid_txns":     cursor_paid_txns,
        "cursor_reimb_txns":    cursor_reimb_txns,
        "barcelona_txns":       barcelona_txns,
        "course_txns":          course_txns,
        "taxfix_txns":          taxfix_txns,
        "iphone_txns":          iphone_txns,
        # WK summary
        "wk_items":             wk_items,
        "total_wk":             total_wk,
        "used_wk":              used_wk,
        "einkuenfte":           einkuenfte,
        # Sonderausgaben
        "rv_deductible":        rv,
        "kv_pv_deductible":     kv_pv,
        "alv_deductible":       alv,
        "total_sonderausgaben": total_sa,
        # zvE + tax
        "zve_mojtaba":          zve_mojtaba,
        "zve_combined":         zve_combined,
        "income_tax":           est,
        "soli":                 soli,
        "total_due":            total_due,
        "refund":               refund,
        "arbeitszimmer_detail": arbeitszimmer_detail if scenario.startswith("arbeit") else None,
    }

# ─── OUTPUT HELPERS ──────────────────────────────────────────────────────────
def print_txns(txns, source, indent="    "):
    """Print individual transactions with source tag."""
    if txns.empty:
        print(f"  {indent}(no transactions found)")
        return
    for _, row in txns.iterrows():
        date    = str(row["Date"])[:10]
        details = str(row["Details"])[:38]
        amt     = row["Amount"]
        ref     = f'  ref: {str(row["Ref"])[:30]}' if "Ref" in txns.columns and pd.notna(row.get("Ref")) else ""
        print(f"  {indent}{date}  {details:<38}  €{amt:>8.2f}  [{source}]{ref}")

def print_report(r, title):
    W   = 68
    sep = "─" * W
    print(f"\n{'═'*W}")
    print(f"  {title}")
    print(f"{'═'*W}")

    # ── Lohnsteuerbescheinigung ──
    print(f"\n  LOHNSTEUERBESCHEINIGUNG — Lucid Genomics GmbH 2025")
    print(f"  {sep}")
    print(f"  {'Bruttoarbeitslohn (Gross):':<46} €{GROSS_INCOME:>10,.2f}")
    print(f"  {'Lohnsteuer withheld:':<46} €{LOHNSTEUER_PAID:>10,.2f}")
    print(f"  {'Solidaritätszuschlag withheld:':<46} €{SOLI_PAID:>10,.2f}")
    print(f"  {'Tax Class:':<46} {'3 (Splitting – joint filing)'}")

    # ── Household costs from statements ──
    print(f"\n  HOUSEHOLD COSTS FROM STATEMENTS (reference)")
    print(f"  {sep}")
    print(f"  Annual rent (Preismeyer) — {len(r['rent_txns'])} transactions:   €{r['annual_rent']:>10,.2f}")
    print(f"  Annual electricity (eprimo) — {len(r['elec_txns'])} transactions: €{r['annual_electricity']:>10,.2f}")

    # ── WERBUNGSKOSTEN ──
    print(f"\n  WERBUNGSKOSTEN DETAIL (with transaction references)")
    print(f"  {sep}")

    # 1. Work Equipment (invoiced)
    print(f"\n  1. Work Equipment (Arbeitsmittel – invoices)")
    for desc, amt in WORK_EQUIPMENT.items():
        print(f"       {desc}   €{amt:>8.2f}")
    print(f"       {'─'*60}")
    print(f"       {'Subtotal:':<54} €{sum(WORK_EQUIPMENT.values()):>8.2f}")

    # 2. iPhone via Zinia
    print(f"\n  2. iPhone via Zinia (BMF 2021, 1-yr useful life, 50% work)")
    print_txns(r["iphone_txns"], "N26")
    print(f"       {'─'*60}")
    print(f"       {'Zinia total paid in 2025:':<54} €{r['iphone_zinia_total']:>8.2f}")
    print(f"       {'× 50% work use:':<54} €{r['iphone_deductible']:>8.2f}")

    # 3. Home scenario
    print(f"\n  3. {list(r['wk_items'].keys())[2]}")
    val = list(r["wk_items"].values())[2]
    if r["arbeitszimmer_detail"]:
        d = r["arbeitszimmer_detail"]
        print(f"       Rent {d['pct']*100:.0f}% of €{r['annual_rent']:,.2f}  = €{d['rent']:,.2f}")
        print(f"       Elec {d['pct']*100:.0f}% of €{r['annual_electricity']:,.2f}  = €{d['elec']:,.2f}")
    print(f"       Deductible:                                            €{val:>8.2f}")

    # 4. OpenAI
    print(f"\n  4. OpenAI ChatGPT Plus — main Revolut (work AI, Jan–Dec)")
    print_txns(r["openai_txns"], "Revolut-main")
    print(f"       {'─'*60}")
    print(f"       {'Total:':<54} €{r['openai_total']:>8.2f}")

    # 5. Cursor
    print(f"\n  5. Cursor IDE — full Jun–Dec (reimbursements treated as part of gross income)")
    print(f"     Paid (Revolut main):")
    print_txns(r["cursor_paid_txns"], "Revolut-main")
    print(f"     Reimbursed by Lucid (N26) — included in gross salary → still deductible:")
    print_txns(r["cursor_reimb_txns"], "N26")
    print(f"       {'─'*60}")
    print(f"       {'Cursor gross paid = deductible:':<54} €{r['cursor_deductible']:>8.2f}")

    # 5b. Barcelona bootcamp flights
    print(f"\n  5b. Barcelona Bootcamp Flights (Reisekosten — reimbursed via N26)")
    print_txns(r["barcelona_txns"], "N26")
    print(f"       {'Deductible (Reisekosten):':<54} €{r['barcelona_deductible']:>8.2f}")

    # 6. Taxfix
    print(f"\n  6. Taxfix — 50% work portion (Anlage N preparation)")
    print_txns(r["taxfix_txns"], "N26")
    print(f"       {'× 50% Anlage N portion:':<54} €{r['taxfix_wk']:>8.2f}")

    # 7. Transport / BVG
    key7 = list(r["wk_items"].keys())[6]
    val7 = list(r["wk_items"].values())[6]
    print(f"\n  7. {key7}")
    if val7 > 0:
        print_txns(r["bvg_txns"], "Revolut-main")
        print(f"       {'─'*60}")
        print(f"       {'Total BVG:':<54} €{val7:>8.2f}")
    else:
        print(f"       (Arbeitszimmer scenario — commuting deduction not applicable)")

    # 8. Language courses
    print(f"\n  8. German Language Courses (Fortbildung)")
    print_txns(r["course_txns"], "Revolut")
    print(f"       {'─'*60}")
    print(f"       {'Total courses:':<54} €{r['total_courses']:>8.2f}")

    # 9. Phone
    print(f"\n  9. Phone — 20% work portion of Drillisch bills")
    print_txns(r["phone_txns"], "Revolut-main")
    print(f"       {'─'*60}")
    print(f"       {'Total Drillisch:':<54} €{r['phone_total']:>8.2f}")
    print(f"       {'× 20% work use:':<54} €{r['phone_work'] if 'phone_work' in r else round(r['phone_total']*0.2,2):>8.2f}")

    # ── WK Summary ──
    print(f"\n  WERBUNGSKOSTEN SUMMARY")
    print(f"  {sep}")
    for k, v in r["wk_items"].items():
        label = k[:48]
        print(f"  {label:<48}  €{v:>10,.2f}")
    print(f"  {sep}")
    print(f"  {'Total Werbungskosten:':<48}  €{r['total_wk']:>10,.2f}")
    print(f"  {'Arbeitnehmer-Pauschbetrag (flat rate):':<48}  €{ARBEITNEHMER_PAUSCHBETRAG:>10,.2f}")
    print(f"  {'⟹ Used (whichever higher):':<48}  €{r['used_wk']:>10,.2f}")
    extra = r["used_wk"] - ARBEITNEHMER_PAUSCHBETRAG
    print(f"  {'Extra vs flat rate:':<48}  €{extra:>10,.2f}")

    # ── Einkünfte ──
    print(f"\n  EINKÜNFTE")
    print(f"  {sep}")
    print(f"  {'Gross:':<48}  €{GROSS_INCOME:>10,.2f}")
    print(f"  {'– Werbungskosten:':<48}  €{r['used_wk']:>10,.2f}")
    print(f"  {'= Einkünfte:':<48}  €{r['einkuenfte']:>10,.2f}")

    # ── Sonderausgaben ──
    print(f"\n  SONDERAUSGABEN (Vorsorgeaufwendungen)")
    print(f"  {sep}")
    print(f"  {'Rentenversicherung (§10 Nr.2):':<48}  €{r['rv_deductible']:>10,.2f}")
    print(f"  {'KV + PV Basisabsicherung (§10 Nr.3):':<48}  €{r['kv_pv_deductible']:>10,.2f}")
    print(f"  {'Arbeitslosenvers. (§10 Nr.3a, capped):':<48}  €{r['alv_deductible']:>10,.2f}")
    print(f"  {sep}")
    print(f"  {'Total Sonderausgaben:':<48}  €{r['total_sonderausgaben']:>10,.2f}")

    # ── zvE + Tax ──
    print(f"\n  ZU VERSTEUERNDES EINKOMMEN (zvE)")
    print(f"  {sep}")
    print(f"  {'Einkünfte:':<48}  €{r['einkuenfte']:>10,.2f}")
    print(f"  {'– Sonderausgaben:':<48}  €{r['total_sonderausgaben']:>10,.2f}")
    print(f"  {'= zvE (Mojtaba):':<48}  €{r['zve_mojtaba']:>10,.2f}")
    print(f"  {'+ Partner income (assumed €0):':<48}  €{0:>10,.2f}")
    print(f"  {'= Combined zvE:':<48}  €{r['zve_combined']:>10,.2f}")

    print(f"\n  TAX CALCULATION (§32a EStG — Splitting-Tarif)")
    print(f"  {sep}")
    print(f"  {'Half-zvE (Splitting formula):':<48}  €{r['zve_combined']/2:>10,.2f}")
    print(f"  {'Einkommensteuer (due):':<48}  €{r['income_tax']:>10,.2f}")
    print(f"  {'Solidaritätszuschlag (due):':<48}  €{r['soli']:>10,.2f}")
    print(f"  {'Total tax due:':<48}  €{r['total_due']:>10,.2f}")
    print(f"  {'Total already withheld (Lohnsteuer):':<48}  €{LOHNSTEUER_PAID:>10,.2f}")

    sign = "REFUND" if r["refund"] >= 0 else "ADDITIONAL PAYMENT DUE"
    print(f"\n  {'━'*W}")
    print(f"  {sign:<48}  €{abs(r['refund']):>10,.2f}")
    print(f"  {'━'*W}")


if __name__ == "__main__":
    DATA_DIR = Path(__file__).parent

    print("\n" + "█"*68)
    print("  GERMAN TAX RETURN 2025 — MOJTABA NIAZI KHALILABAD")
    print("  Sources: Revolut (main + secondary) + N26 + invoices")
    print("█"*68)

    scenarios = [
        ("homeoffice_pauschale",
         "SCENARIO A: Homeoffice-Pauschale (€6×210 days)"),
        ("arbeitszimmer_20",
         "SCENARIO B: Arbeitszimmer 20% of apartment"),
        ("arbeitszimmer_25",
         "SCENARIO C: Arbeitszimmer 25% of apartment"),
    ]

    results = []
    for key, title in scenarios:
        r = calculate(str(DATA_DIR), key)
        r["phone_work"] = round(r["phone_total"] * 0.20, 2)
        print_report(r, title)
        results.append((title, r["refund"]))

    print(f"\n\n{'═'*68}")
    print("  COMPARISON SUMMARY")
    print(f"{'═'*68}")
    for title, refund in results:
        bar = "█" * int(refund / 60) if refund > 0 else ""
        print(f"  {title[-55:]:55}  €{refund:>8,.2f}  {bar}")

    best_title, best_refund = max(results, key=lambda x: x[1])
    print(f"\n  BEST OPTION: {best_title}")
    print(f"  Estimated refund: €{best_refund:,.2f}")
    print(f"\n  Filing deadline: 31 July 2026")
    print(f"  File via: elster.de (free, official)")
    print(f"{'═'*68}")
