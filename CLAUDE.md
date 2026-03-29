# Project Daedalus — CLAUDE.md

## Project Overview

**Mons Civitas Deal Analyzer** — A production real estate development analysis platform for Eli (Mons Civitas / First Quarter LLC). Handles deal analysis, deal structure optimization, and branded investor-facing document generation across four deal types.

**Primary user:** Eli — developer structuring deals across First Quarter LLC, Mons Dev, and The Oakmont Company under the Mons Civitas umbrella.

---

## Architecture

```
Project-Daedalus/
├── frontend/          # Next.js 14+ App Router, TypeScript, Tailwind, Recharts
├── backend/           # Python FastAPI — financial engines, optimizer, exports
└── CLAUDE.md
```

### Frontend Stack
- **Framework:** Next.js 14+ (App Router)
- **Language:** TypeScript
- **Styling:** Tailwind CSS
- **Charts:** Recharts
- **State:** Zustand

### Backend Stack
- **Framework:** Python FastAPI
- **Database:** SQLite (single-user MVP), upgrade path to PostgreSQL
- **Optimization:** scipy.optimize or PuLP
- **Exports:** openpyxl (XLSX), python-docx (DOCX), WeasyPrint or Playwright (PDF)

---

## Build Phases

| Phase | Scope | Status |
|-------|-------|--------|
| 1 | Core BTS engine + basic UI (deal selector, inputs, overview) | 🔲 Not started |
| 2 | All deal types (BTR, VA, LD) + partners + waterfall + cash flow tab | 🔲 Not started |
| 3 | Investor view + XLSX/DOCX/PDF exports | 🔲 Not started |
| 4 | Optimization engine + Optimize tab | 🔲 Not started |
| 5 | Versioning, cloning, comparison, portfolio dashboard | 🔲 Not started |

---

## Financial Engine Rules (Critical)

These rules were validated against the Farmville reference deal. Do not deviate without good reason.

1. **Never hardcode calculated values.** Every output in XLSX exports must be a formula.

2. **Interest accrues on drawn balance only**, not total loan commitment. `interest = (beginningBalance + draws) × annualRate / 12`

3. **Loan mechanics:**
   - Draw when NCF < 0, up to (maxLoan − currentBalance)
   - Repay when NCF > 0, up to currentBalance
   - `endBalance = beginBalance + draws + repayments` (repayments are negative)

4. **Commission is dynamic** — always calculated as % of *actual escalated revenue*, never hardcoded from base price.

5. **Peak capital ≠ total project cost.** Capital Deployed = cumCosts − cumRev + origFee. Peak = max across all months. This is the central investor pitch — always display prominently.

6. **Fees are project costs, not add-ons.** Dev fee and mgmt fee reduce the profit pool before equity splits. They are budget line items, not bonuses on top of the split.

7. **LP returns** = interest income (proportional) + origination fee (proportional) + equity share of net profit. ROI is calculated on peak capital at risk, not total project cost.

8. **Guard against phantom months.** Never generate costs, revenue, or interest beyond `deal.duration`.

9. **Pre-financing vs. all-in:** Keep dev costs and financing costs in separate labeled sections. Never credit interest inside the dev budget.

10. **XLSX cross-tab references:** Use named ranges or a strict immutable row mapping to prevent formula drift when rows are added.

---

## Farmville Reference Deal (Validation Benchmark)

**68-lot townhome development, Farmville Alabama.** Use for engine validation.

**Expected base-case outputs:**
- Total Revenue: ~$34,104,409
- Total Dev Costs: ~$23,343,265 (incl. 6% commission on escalated revenue)
- Total Interest: ~$940,000
- Net Profit: ~$9,700,000
- Net Margin: ~28.5%
- Peak Capital Deployed: ~$8,161,000
- Capital Efficiency: ~35%
- Investor (60% LP): Total ~$6,880,000, ROI ~84%, Ann ~22%
- First Quarter GP (40%): Total ~$4,480,000 ($600K fees + equity)

See `MONS_CIVITAS_BUILD_SPEC.md` for full cost schedule and deal parameters.

---

## API Design

Base path: `/api`

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/deals` | Create deal |
| GET | `/deals` | List all deals |
| GET | `/deals/{id}` | Get deal |
| PUT | `/deals/{id}` | Update deal |
| DELETE | `/deals/{id}` | Delete deal |
| POST | `/deals/{id}/duplicate` | Clone deal |
| POST | `/calculate` | Stateless engine run (real-time UI) |
| POST | `/scenarios` | Batch scenario run |
| POST | `/optimize` | Run optimizer |
| GET | `/export/{id}/pdf` | Branded PDF |
| GET | `/export/{id}/docx` | Executive summary DOCX |
| GET | `/export/{id}/xlsx` | Pro forma XLSX |

`/api/calculate` is **stateless** — receives full deal object, returns computed model. Called on every input change for real-time results.

---

## Branding

| Element | Value |
|---------|-------|
| Background | `stone-950` (#0c0a09) |
| Cards | `stone-900` (#1c1917) |
| Borders | `stone-800` (#292524) |
| Primary text | `stone-100` (#f5f5f4) |
| Secondary text | `stone-500` (#78716c) |
| Accent | `amber-600` (#d97706) |
| Positive | `emerald-400` (#34d399) |
| Negative | `red-400` (#f87171) |
| Capital deployed chart | amber |
| Revenue | emerald |
| Costs | red |
| Loan balance | indigo |
| Body font | DM Sans (Google Fonts) |
| Number font | DM Mono (Google Fonts) |
| Logo | "MC" in DM Mono bold on amber-600 rounded square |

---

## Deal Types

| ID | Name | Icon |
|----|------|------|
| `buildToSell` | Build-to-Sell | 🏗️ |
| `buildToRent` | Build-to-Rent | 🏠 |
| `valueAdd` | Value-Add Acquisition | 📈 |
| `landDev` | Land Development | 🗺️ |

---

## Common Mistakes to Avoid

- Hardcoding sensitivity scenarios — they must always recompute from live inputs
- Cross-tab XLSX formulas that break when rows are inserted — use named ranges
- Mixing interest income into the dev budget as a credit
- Showing total project cost when peak capital is what matters for investors
- Calculating interest on loan commitment rather than drawn balance
- Generating values in months beyond `deal.duration`
