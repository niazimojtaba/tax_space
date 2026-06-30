# German Tax Return Assistant (Einkommensteuererklärung)

This project helps employees in Germany calculate their income tax return, identify all deductible expenses from bank statements, generate a detailed PDF report, and prepare an ELSTER submission script.

## Features

- **Tax Calculation**: Automatically calculates tax refunds based on Lohnsteuerbescheinigung
- **Expense Detection**: Scans bank statements for deductible work equipment, subscriptions, and professional expenses
- **Home Office**: Calculates both Homeoffice-Pauschale and Arbeitszimmer deductions
- **PDF Report**: Generates a detailed PDF with all transactions and calculations
- **ELSTER Submission**: Prepares a script to auto-fill ELSTER forms

## Getting Started

1. Place your documents in this folder:
   - `lohnsteuerbescheinigung.pdf` (employer year-end certificate)
   - Bank statement CSV files (Revolut, N26, or any bank)
   - Invoice PDFs for work equipment (optional)

2. Run the tax calculator:
   ```bash
   python3 tax_calculator_2025.py
   ```

3. Generate the PDF report:
   ```bash
   python3 generate_tax_pdf.py
   ```

4. Use the ELSTER submission script with the Claude Chrome extension

## Tax Year 2025

- **Filing Deadline**: 31 July 2026
- **Tax-Free Allowance**: €12,096
- **Flat Werbungskosten**: €1,230
- **Home Office Deduction**: up to €1,260/year

## Requirements

- Python 3.x
- pandas
- reportlab

Install dependencies:
```bash
pip install pandas reportlab
```

## Documentation

See `CLAUDE.md` for detailed instructions and German tax law reference.
