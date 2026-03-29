# Mons Civitas Deal Analyzer

Internal real estate development analysis platform for Mons Civitas. Handles deal modeling, structure optimization, and branded investor document generation across four deal types.

---

## Running

```bash
# From the repo root — starts both servers
npm run dev
```

Frontend: `http://localhost:3000`
Backend API: `http://localhost:8000`

### First-time setup

```bash
# Frontend dependencies
npm install --prefix frontend

# Backend dependencies
cd backend && pip install -r requirements.txt
```

---

## Stack

| Layer | Tech |
|-------|------|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS |
| Charts | Recharts |
| Backend | Python FastAPI, aiosqlite |
| Optimizer | scipy (differential evolution) |
| Exports | openpyxl (XLSX), python-docx (DOCX), Playwright (PDF) |

---

## Project Structure

```
Project-Daedalus/
├── frontend/
│   ├── app/
│   │   ├── page.tsx                   # Portfolio dashboard / deal selector
│   │   ├── compare/page.tsx           # Side-by-side deal comparison
│   │   └── deal/[id]/
│   │       ├── page.tsx               # Deal workspace (tabbed)
│   │       ├── SnapshotsPanel.tsx     # Version snapshot slide-over
│   │       ├── print/page.tsx         # Print-optimized investor view (Playwright target)
│   │       └── tabs/
│   │           ├── OverviewTab.tsx    # Key metrics + scenario table
│   │           ├── InputsTab.tsx      # All deal inputs
│   │           ├── CashFlowTab.tsx    # Monthly charts + table
│   │           ├── InvestorTab.tsx    # Branded investor view + export buttons
│   │           └── OptimizeTab.tsx    # Optimizer UI
│   └── lib/
│       ├── types.ts                   # All TypeScript interfaces
│       ├── api.ts                     # API client
│       ├── defaults.ts                # Default deal factory (Farmville BTS defaults)
│       └── fmt.ts                     # fmt(), fmtK(), pct() formatters
├── backend/
│   ├── main.py                        # FastAPI app + all endpoints
│   ├── models/deal.py                 # Pydantic deal schema
│   ├── engines/
│   │   ├── common.py                  # Loan model, IRR solver, partner returns, waterfall
│   │   ├── build_to_sell.py
│   │   ├── build_to_rent.py
│   │   ├── value_add.py
│   │   └── land_dev.py
│   ├── optimizer/                     # scipy differential_evolution optimizer
│   ├── exports/
│   │   ├── xlsx_generator.py          # 4-tab Excel with live formulas
│   │   ├── docx_generator.py          # Branded Word executive summary
│   │   └── pdf_generator.py           # Playwright PDF from /print route
│   └── db/
│       └── database.py                # SQLite (deals + snapshots tables)
└── package.json                       # Root: concurrently dev script
```

---

## Deal Types

| Type | ID | Description |
|------|----|-------------|
| Build-to-Sell | `buildToSell` | Phased construction + unit sales with price escalation |
| Build-to-Rent | `buildToRent` | Construction → lease-up → hold → exit at cap rate |
| Value-Add | `valueAdd` | Acquire → renovate → stabilize → exit |
| Land Development | `landDev` | Infrastructure + lot sales by phase |

---

## API

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/api/deals` | List all deals |
| `POST` | `/api/deals` | Create deal |
| `GET` | `/api/deals/{id}` | Get deal |
| `PUT` | `/api/deals/{id}` | Update deal |
| `DELETE` | `/api/deals/{id}` | Delete deal |
| `POST` | `/api/deals/{id}/duplicate` | Clone deal |
| `GET` | `/api/deals/{id}/snapshots` | List snapshots |
| `POST` | `/api/deals/{id}/snapshots` | Save snapshot |
| `DELETE` | `/api/snapshots/{id}` | Delete snapshot |
| `POST` | `/api/snapshots/{id}/restore` | Restore snapshot as new deal |
| `POST` | `/api/calculate` | Stateless model run (called on every input change) |
| `POST` | `/api/scenarios` | Batch scenario runs |
| `POST` | `/api/optimize` | Run deal structure optimizer |
| `GET` | `/api/portfolio` | All deals with calculated models |
| `GET` | `/api/export/{id}/xlsx` | Pro forma spreadsheet |
| `GET` | `/api/export/{id}/docx` | Executive summary Word doc |
| `GET` | `/api/export/{id}/pdf` | Investor PDF (requires frontend on :3000) |

`/api/calculate` is stateless — it receives a full deal object and returns the computed model. Called on every keystroke for real-time results.

---

## Financial Engine Rules

These rules are validated against the Farmville reference deal (68-lot townhome, Alabama).

1. **Interest accrues on drawn balance only** — `interest = (beginBal + draws) × annualRate / 12`
2. **Draw when NCF < 0**, repay when NCF > 0, up to outstanding balance
3. **Commission is dynamic** — always `% of actual escalated revenue`, never hardcoded
4. **Peak capital ≠ total cost** — `deployed = cumCosts − cumRev + origFee`. Peak is the investor pitch.
5. **Fees are project costs** — dev fee and mgmt fee reduce the profit pool before equity splits
6. **LP returns** = interest income + origination fee + equity share of net profit. ROI on peak capital, not total cost.
7. **No phantom months** — never generate costs, revenue, or interest beyond `deal.duration`

### Farmville Validation Benchmarks

| Metric | Expected |
|--------|----------|
| Total Revenue | ~$34,104,409 |
| Total Dev Costs | ~$23,343,265 |
| Total Interest | ~$940,000 |
| Net Profit | ~$9,700,000 |
| Net Margin | ~28.5% |
| Peak Capital | ~$8,161,000 |
| Capital Efficiency | ~35% |
| Investor (60% LP) ROI | ~84% (~22% annualized) |

---

## Optimizer

The Optimize tab uses `scipy.differential_evolution` (global search) to find the best deal structure given a chosen objective and constraints.

**Objectives:** Max net profit, max LP ROI, max IRR, max capital efficiency, min peak capital

**Variables:** LTC (40–90%), LP equity share (20–90%), price/revenue multiplier (80–130%), origination points (0–3%)

**Guardrails:** Min margin %, max peak capital $, min LP ROI %, max LTC %

Accepted results can be applied directly to the deal with one click.

---

## Exports

All exports are triggered from the Investor View tab.

| Export | Contents |
|--------|----------|
| XLSX | 4-tab pro forma with live Excel formulas (Inputs, Budget, Cash Flow, Returns) |
| DOCX | Branded executive summary with metrics, budget, partner table, stress test |
| PDF | Playwright renders `/deal/{id}/print` to A4 PDF — requires frontend running |

---

## Branding

| Element | Value |
|---------|-------|
| Background | `stone-950` |
| Cards | `stone-900` |
| Accent | `amber-600` |
| Positive | `emerald-400` |
| Negative | `red-400` |
| Body font | DM Sans |
| Number font | DM Mono |
| Logo | "MC" on amber-600 rounded square |
