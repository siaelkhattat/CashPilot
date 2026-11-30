# Dataset research and selection

Last verified: 2026-11-30 (Africa/Casablanca).

## Selection: U.S. Treasury Daily Treasury Statement

**Original source:** U.S. Department of the Treasury, Bureau of the Fiscal Service,
[Daily Treasury Statement](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/operating-cash-balance).

**Direct API:**
`https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance`

**Why selected:** this is the strongest lawful candidate because it contains observed
cash-flow and cash-balance concepts together: opening balance, deposits, withdrawals,
and closing balance. That supports daily/weekly reconciliation and genuine historical
liquidity analysis. It does not require treating sales as cash or inventing an opening
balance. The source is public-sector treasury data, not a corporate bank ledger, which
limits transferability to corporate treasury.

### Verified properties

| Property | Evidence / interpretation |
|---|---|
| Reality | Official daily cash and debt operations of the U.S. Treasury. |
| Coverage | 2005-10-03 onward; released daily. CashPilot defaults to 2015 onward to retain more than ten years while avoiding unnecessary local volume. |
| Grain | One row per record date and account-type line in DTS Table I. Business days/reporting days rather than a complete calendar. |
| Currency/unit | USD, rounded to the nearest million. API metadata format is `$1,000,000`. Native unit is preserved. |
| Flow semantics | `Total TGA Deposits (Table II)` and `Total TGA Withdrawals (Table II) (-)` are cash deposits and withdrawals. They are not revenue/expense categories. Negative source figures can represent returns/reversals and require review rather than silent sign changes. |
| Balance semantics | TGA opening and closing balances are observed. Since the April 2022 source redesign, closing balance is encoded as its own `account_type` row and value appears in `open_today_bal`; earlier rows can use `close_today_bal`. |
| Missingness | Official notes state `close_today_bal` is null from 2022-04-18 onward due to the DTS structure change. This is structural, not zero. |
| License | Fiscal Data states that data is free and unrestricted for copying, adapting, redistribution, commercial, or non-commercial use. |
| Access | Open REST API; no account, registration, token, or paid service. CSV/JSON/XML supported. |

Official references: [dataset and data dictionary](https://fiscaldata.treasury.gov/datasets/daily-treasury-statement/operating-cash-balance),
[API access and license](https://fiscaldata.treasury.gov/api-documentation/).

### Source schema used

- `record_date`: publication/reporting date (`YYYY-MM-DD`).
- `account_type`: identifies opening balance, deposits, withdrawals, closing balance,
  and historical account variants.
- `close_today_bal`, `open_today_bal`, `open_month_bal`,
  `open_fiscal_year_bal`: source currency fields in USD millions; API returns strings
  and literal `null` strings.
- `src_line_nbr`, `table_nbr`, `table_nm`, `sub_table_name`: report lineage.
- Fiscal/calendar fields: source-provided period attributes.

Natural-key expectation for the selected table is (`record_date`, `account_type`). Raw
files remain immutable. The acquisition manifest records URL, filter, retrieval time,
row count, API metadata, and SHA-256.

### Acquisition and inspection

```bash
uv run cashpilot-acquire --start-date 2015-01-01
uv run cashpilot-validate data/raw/dts_operating_cash_balance_<timestamp>.csv \
  --quarantine data/quarantine/rejected_rows.csv
```

The generated data is not committed. This avoids repository bloat while preserving a
lawful, deterministic acquisition path. Exact retrieved observations can change only
if the official publisher revises history; manifests make such changes detectable.

### Inspection evidence (2026-11-30 retrieval)

- File: `dts_operating_cash_balance_20261130T100618Z.csv` (local, ignored).
- SHA-256: `b087cd4bfb7c4b5eb2f8066861f630394bc222efe2845b314e28d0cac30774ad`.
- 10,122 rows × 16 fields; 2,989 unique reporting dates from 2015-01-02 through
  2026-11-25; zero duplicate (`record_date`, `account_type`) keys.
- Zero rows rejected by the M1 schema/date/numeric validator.
- 4,620 `close_today_bal` values are structurally null. The alternate balance fields
  required by the post-2022 format are complete; nulls were not imputed.
- The four-row TGA regime has 1,155 complete reporting dates from 2022-04-18 through
  2026-11-25. It contains no negative total deposit or withdrawal magnitudes.
- `opening + deposits - withdrawals - closing` ranges from -1 to +1 USD million; 775
  dates reconcile exactly and 380 differ by one million. This is consistent with every
  source component being independently rounded to the nearest USD million. CashPilot
  therefore uses an explicit ±1 million reconciliation tolerance and preserves the
  source closing balance rather than replacing it with a derived figure.

## Alternatives evaluated

### 2. PKDD'99 Czech financial dataset (Berka)

- Original source: Petr Berka / Prague University of Economics and Business, PKDD'99
  Discovery Challenge. The historical host distributes `data_berka.zip`; mirrors and
  the CTU Prague relational repository remain available.
- Real, anonymized Czech retail-bank data from 1993–1998: roughly 1.06 million ledger
  transactions across 4,500 accounts, with dates, transaction type, amount, balance,
  operation and counterparty-related fields. Currency is Czech koruna (CZK).
- Strength: true ledger amounts and balances; a single account could be isolated
  without combining unrelated customers.
- Rejection reason: it represents personal retail accounts rather than one corporate
  treasury, and the original distribution does not state a clear modern license.
  CashPilot will not redistribute or depend on a mirror with uncertain rights.
- Reference: [original description preserved in the challenge guide](https://raw.githubusercontent.com/ldaniel/Predictive-Analytics/master/enunciation/PKDD%2799%C2%A0Discovery%C2%A0Challenge.pdf).

### 3. UCI Online Retail II

- Original source: Daqing Chen, UCI Machine Learning Repository,
  [DOI 10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D).
- Real invoice-line data for one UK non-store retailer, 2009-12-01 through 2011-12-09,
  1,067,371 rows. Fields include invoice, product, quantity, invoice timestamp, unit
  price, customer and country. Prices are in pounds sterling; cancellations are marked.
- License: Creative Commons Attribution 4.0.
- Missingness: customer identifiers are missing on a material fraction of rows; the
  source explicitly reports missing values.
- Rejection reason: invoices and cancellations are accrual/sales events. No payment
  date, cash direction, bank balance or evidence of collection exists, so invoice value
  cannot truthfully be labeled realized cash inflow or used for liquidity forecasting.

## Scope consequences

- CashPilot forecasts public-sector TGA deposits, withdrawals, net flow, and observed
  balance paths as a treasury-method demonstration. It does not claim corporate model
  performance.
- DSO, DPO, DIO, working capital and invoice-delay prediction are unavailable because
  the selected dataset contains no invoices, receivables, payables, inventory or credit
  sales/purchases.
- Fiscal Data's categories can support descriptive cash-type analysis, but CashPilot
  will not relabel them as corporate customers, suppliers, revenue, or expenses.

