# German Tax Return Assistant (Einkommensteuererklärung)

This project helps employees in Germany calculate their income tax return, identify all deductible expenses from bank statements, generate a detailed PDF report, and prepare an ELSTER submission script.

---

## When someone opens this project, do the following:

### STEP 1 — Greet and collect documents

Say exactly this:

> "Welcome to the German Tax Return Assistant. I will calculate your tax refund, find all deductible expenses from your bank statements, and prepare everything you need for ELSTER.
>
> Please place the following files in this folder and tell me when they are ready:"

Then ask for these documents one group at a time:

**Required — without these we cannot calculate:**
- [ ] `lohnsteuerbescheinigung.pdf` — your Lohnsteuerbescheinigung (payslip certificate) from your employer. This is the document your employer sends you at year end showing your gross salary, tax withheld, and social security contributions. If you have more than one employer, provide all of them.
- [ ] Bank statements covering the full tax year — export as CSV from your bank app:
  - Revolut: Settings → Statements → Export CSV (full year)
  - N26: Account → Statements → Export CSV (full year)
  - Any other bank you use for work expenses or salary

**Recommended — increases your refund:**
- [ ] Invoices (PDF or image) for any work equipment purchased during the year: laptop, monitor, desk, keyboard, chair, cables, printer, phone, etc.
- [ ] Receipts for professional courses, language classes, certifications

**Your personal details needed:**
- Full name
- Home address
- Date of birth
- Steuer-ID (11-digit, on your Lohnsteuerbescheinigung)
- Steuernummer (on any previous Finanzamt letter or bank refund reference)
- IBAN (bank account for receiving the refund)
- Marital status and partner name (if married/filing jointly)
- Tax class (Steuerklasse — on your payslip or Lohnsteuerbescheinigung)

---

### STEP 2 — Read all documents

Once the user confirms files are in the folder:

1. Read the Lohnsteuerbescheinigung PDF and extract:
   - Gross income (Bruttoarbeitslohn, Line 3)
   - Lohnsteuer withheld (Line 4)
   - Solidaritätszuschlag (Line 5)
   - Rentenversicherung employee (Line 23a)
   - Krankenversicherung (Line 25)
   - Pflegeversicherung (Line 26)
   - Arbeitslosenversicherung (Line 27)
   - Steuerklasse
   - Identifikationsnummer (Steuer-ID)
   - Employment period

2. Read all bank statement CSVs. Common formats:
   - **Revolut**: columns `Type, Product, Started Date, Completed Date, Description, Amount, Fee, Currency, State, Balance` — filter `State == COMPLETED`
   - **N26**: columns `Booking Date, Value Date, Partner Name, Partner Iban, Type, Payment Reference, Account Name, Amount (EUR), ...`
   - **Other banks**: adapt column names accordingly — ask the user if unsure

3. Read all invoice PDFs and extract: item name, date, amount.

---

### STEP 3 — Identify deductible expenses

Search the bank statements for these categories. For each match, record the date, description, amount, and source account.

**Arbeitsmittel (work equipment) — 100% deductible, 1-year rule for computers/phones (BMF 26.02.2021):**
- Laptops, computers, tablets, smartphones → 100% if exclusively work use; 50% if mixed
- Monitors, keyboards, mice, webcams, headsets → 100% work
- Desk, office chair, lamp → 100% if used exclusively for work
- Cables, adapters, hard drives → 100% work
- Printer → 100% work
- Search statements for: Amazon, Apple, Saturn, MediaMarkt, IKEA, Otto, and any invoice names the user provides
- Also check any BNPL/installment services (Zinia, Klarna, PayPal Pay Later) — ask user what was purchased

**Professional subscriptions:**
- AI tools: OpenAI/ChatGPT, Cursor, GitHub Copilot, Perplexity → 100% deductible if used for work
- Cloud storage for work: Google Drive, Dropbox → proportional
- Search statements for: OpenAI, Cursor, GitHub, Anthropic, Google, Dropbox

**Employer reimbursements — important:**
- If employer reimbursed any work expenses (e.g., Cursor subscription, work equipment, travel), check whether these appear in the Lohnsteuerbescheinigung gross income
- If reimbursements ARE in gross income → the underlying expense is still fully deductible
- If reimbursements are tax-free (separate transfer, not in gross) → reduce the deductible amount accordingly
- Search N26/bank for credits from employer with references like "Reimbursement", "Cursor", "flight", "equipment"

**Home office:**
- Option A — Homeoffice-Pauschale: €6/day × max 210 days = €1,260/year (no dedicated room needed)
- Option B — Arbeitszimmer: proportional rent + electricity if you have a dedicated work room
  - Ask user: what % of apartment is used as office? (typically 15–25%)
  - Search statements for rent (Miete) and electricity (Strom) payments
  - Calculate: rent × % + electricity × %
- Calculate both and recommend whichever is higher

**Transport:**
- BVG Deutschlandticket or other public transport passes → fully deductible (commuting days)
- If claiming Arbeitszimmer as first workplace → do NOT claim commuting costs for same days
- Search statements for: BVG, Berliner Verkehrsbetriebe, DB, Deutsche Bahn, MVG, HVV, etc.

**Business travel (Reisekosten):**
- Flights, trains, hotels for work trips → 100% deductible
- If employer reimbursed → still deductible if in gross income
- Search for: Lufthansa, Ryanair, EasyJet, Pegasus, DB, hotel names, Airbnb (work trips)

**Language courses (Fortbildung):**
- German language courses for foreign employees → fully deductible
- Other professional training, certifications, bootcamps → fully deductible
- Search statements for: Volkshochschule, DeutschAkademie, Neue Schule, Goethe Institut, Udemy, Coursera, LinkedIn Learning

**Phone (Telekommunikation):**
- 20% of annual phone bill deductible without documentation
- With a 3-month usage log: actual work percentage
- Search statements for: Drillisch, Telekom, Vodafone, O2, congstar, Aldi Talk, etc.

**Tax preparation:**
- Taxfix, WISO, SteuerGo, Steuerberater fees → 50% deductible as Werbungskosten (Anlage N portion)

---

### STEP 4 — Update the calculator script

Open `tax_calculator_2025.py` and update:

1. **LOHNSTEUERBESCHEINIGUNG section** at the top — replace with values from the user's document
2. **WORK_EQUIPMENT dict** — replace with items from the user's invoices
3. The script automatically reads bank statements for all other amounts

Rename bank statement files to match the patterns:
- Revolut main account: must contain `en-us` in filename
- Revolut second account: must contain `_en_` in filename  
- N26: must be named exactly `n26_statements.csv`
- If the user has different banks, update the loader functions accordingly

Run the script:
```bash
pip install pandas reportlab
python3 tax_calculator_2025.py
```

---

### STEP 5 — Generate PDF

```bash
python3 generate_tax_pdf.py
```

This creates `tax_return_YYYY_[name].pdf` with all transactions and calculations.

---

### STEP 6 — Prepare ELSTER submission

Generate a script for the Claude Chrome extension by filling in:

```
Name:               [from user]
Date of birth:      [from Lohnsteuerbescheinigung]
Steuer-ID:          [from Lohnsteuerbescheinigung — 11 digits]
Steuernummer:       [from previous Finanzamt letter or bank refund reference]
IBAN:               [from user]
Steuerklasse:       [from Lohnsteuerbescheinigung]
Employer:           [from Lohnsteuerbescheinigung]
Gross income:       [Line 3]
Lohnsteuer paid:    [Line 4]
[all Werbungskosten amounts from calculation]
```

Tell the user to:
1. Log in at elster.de → Mein ELSTER
2. Open Claude Chrome extension
3. Paste the generated script
4. The extension will fill the form field by field and ask for anything missing

**Filing deadline: 31 July of the following year** (e.g., for 2025 tax year → 31 July 2026)

---

## German Tax Law Reference (2025)

### Tax brackets (§32a EStG 2025)
| Income | Rate |
|--------|------|
| Up to €12,096 | 0% |
| €12,097 – €17,430 | 14–24% (progressive) |
| €17,431 – €68,481 | 24–42% (progressive) |
| €68,482 – €277,825 | 42% |
| Above €277,826 | 45% |

Solidaritätszuschlag: 5.5% of income tax (waived if income tax below €18,130)

### Splitting-Tarif (married/joint filing)
Tax is calculated on half the combined income, then doubled. Significantly reduces tax for couples with income difference.

### Key allowances
| Item | Amount |
|------|--------|
| Grundfreibetrag (tax-free) | €12,096 |
| Arbeitnehmer-Pauschbetrag (flat Werbungskosten) | €1,230 |
| Homeoffice-Pauschale max | €1,260 (210 days × €6) |
| Soli threshold | €18,130 |

### Sonderausgaben (§10 EStG) — auto-deducted
- Rentenversicherung employee share → fully deductible
- Krankenversicherung + Pflegeversicherung → fully deductible
- Arbeitslosenversicherung → capped (employer KV subsidy usually exceeds cap → €0)

---

## Notes for Claude

- Always calculate and present all three home office scenarios (Homeoffice-Pauschale, Arbeitszimmer 20%, Arbeitszimmer 25%) and recommend the highest refund
- Never invent or estimate values — if a document is missing, ask for it
- Round all amounts to 2 decimal places
- All deductions require receipts/invoices or bank statement evidence — remind the user to keep them
- Do not include personal expenses: clothing (unless uniform), food, fitness, personal travel, gifts
- The Finanzamt may request supporting documents after filing — the PDF report and bank statements are the evidence
- If the user has income from multiple employers, freelance income (Anlage G/S), capital gains (Anlage KAP), or rental income (Anlage V), flag these as requiring additional annexes and more complex calculation

---

## File naming convention for this project

```
lohnsteuerbescheinigung.pdf          ← employer year-end certificate
account-statement-[bank]-[year].csv  ← bank statements
invoice_[item].pdf                   ← work equipment invoices
tax_calculator_2025.py               ← calculation script
generate_tax_pdf.py                  ← PDF generation script
tax_return_[year]_[name].pdf         ← generated output
elster_fill_script.txt               ← generated ELSTER prompt
```
