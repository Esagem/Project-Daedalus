"""
Mons Civitas Deal Analyzer — FastAPI backend
"""
from __future__ import annotations
import uuid
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pydantic import BaseModel

from fastapi.responses import Response
from models.deal import Deal
from engines import run_model
from db.database import (
    init_db, list_deals, get_deal, upsert_deal, delete_deal,
    list_snapshots, create_snapshot, get_snapshot, delete_snapshot,
)
from exports.xlsx_generator import generate_xlsx
from exports.docx_generator import generate_docx
from exports.pdf_generator import generate_pdf
from optimizer import run_optimize, OptimizeRequest


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(title="Mons Civitas Deal Analyzer", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Health ───────────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health():
    return {"status": "ok"}


# ── Deal CRUD ────────────────────────────────────────────────────────────────

@app.get("/api/deals")
async def api_list_deals():
    return await list_deals()


@app.get("/api/deals/{deal_id}")
async def api_get_deal(deal_id: str):
    d = await get_deal(deal_id)
    if d is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    return d


@app.post("/api/deals", status_code=201)
async def api_create_deal(deal: Deal):
    deal.id = str(uuid.uuid4())
    await upsert_deal(deal.model_dump())
    return deal


@app.put("/api/deals/{deal_id}")
async def api_update_deal(deal_id: str, deal: Deal):
    existing = await get_deal(deal_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    deal.id = deal_id
    await upsert_deal(deal.model_dump())
    return deal


@app.delete("/api/deals/{deal_id}", status_code=204)
async def api_delete_deal(deal_id: str):
    ok = await delete_deal(deal_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Deal not found")


@app.post("/api/deals/{deal_id}/duplicate", status_code=201)
async def api_duplicate_deal(deal_id: str):
    existing = await get_deal(deal_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    existing["id"] = str(uuid.uuid4())
    existing["name"] = existing.get("name", "") + " (Copy)"
    deal = Deal(**existing)
    await upsert_deal(deal.model_dump())
    return deal


# ── Calculation (stateless) ──────────────────────────────────────────────────

@app.post("/api/calculate")
async def api_calculate(deal: Deal):
    """
    Stateless engine endpoint. Receives full deal object, returns computed model.
    Called on every input change for real-time frontend results.
    """
    return run_model(deal)


# ── Batch scenarios ──────────────────────────────────────────────────────────

class ScenarioRequest(BaseModel):
    deal: Deal
    scenarios: list[dict]   # list of {name, costAdj, priceAdj}


@app.post("/api/scenarios")
async def api_scenarios(req: ScenarioRequest):
    results = []
    for s in req.scenarios:
        d = req.deal.model_copy(deep=True)
        d.sensitivity.costAdj = s.get("costAdj", 0.0)
        d.sensitivity.priceAdj = s.get("priceAdj", 0.0)
        result = run_model(d)
        results.append({"name": s.get("name", ""), **result})
    return results


# ── Exports ──────────────────────────────────────────────────────────────────

@app.get("/api/export/{deal_id}/xlsx")
async def api_export_xlsx(deal_id: str):
    data = await get_deal(deal_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    deal = Deal(**data)
    xlsx_bytes = generate_xlsx(deal)
    safe_name = (deal.name or "deal").replace(" ", "_")
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_ProForma.xlsx"'},
    )


@app.get("/api/export/{deal_id}/docx")
async def api_export_docx(deal_id: str):
    data = await get_deal(deal_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    deal = Deal(**data)
    docx_bytes = generate_docx(deal)
    safe_name = (deal.name or "deal").replace(" ", "_")
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_ExecutiveSummary.docx"'},
    )


@app.get("/api/export/{deal_id}/pdf")
async def api_export_pdf(deal_id: str):
    """Generates a branded investor PDF using reportlab (no frontend required)."""
    data = await get_deal(deal_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    deal = Deal(**data)
    try:
        pdf_bytes = generate_pdf(deal)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {e}")
    safe_name = (deal.name or "deal").replace(" ", "_")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}_InvestorSummary.pdf"'},
    )


# ── Snapshots ─────────────────────────────────────────────────────────────────

class SnapshotCreate(BaseModel):
    name: str


@app.get("/api/deals/{deal_id}/snapshots")
async def api_list_snapshots(deal_id: str):
    existing = await get_deal(deal_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    return await list_snapshots(deal_id)


@app.post("/api/deals/{deal_id}/snapshots", status_code=201)
async def api_create_snapshot(deal_id: str, body: SnapshotCreate):
    data = await get_deal(deal_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Deal not found")
    snap = await create_snapshot(deal_id, body.name, data)
    return snap


@app.delete("/api/snapshots/{snap_id}", status_code=204)
async def api_delete_snapshot(snap_id: str):
    ok = await delete_snapshot(snap_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Snapshot not found")


@app.post("/api/snapshots/{snap_id}/restore", status_code=201)
async def api_restore_snapshot(snap_id: str):
    """Creates a new deal from the snapshot (non-destructive restore)."""
    data = await get_snapshot(snap_id)
    if data is None:
        raise HTTPException(status_code=404, detail="Snapshot not found")
    data["id"] = str(uuid.uuid4())
    data["name"] = data.get("name", "") + " (Restored)"
    deal = Deal(**data)
    await upsert_deal(deal.model_dump())
    return deal


# ── Portfolio ─────────────────────────────────────────────────────────────────

@app.get("/api/portfolio")
async def api_portfolio():
    """Returns all deals with their calculated models for portfolio dashboard."""
    deals_meta = await list_deals()
    results = []
    for meta in deals_meta:
        data = await get_deal(meta["id"])
        if data is None:
            continue
        try:
            deal = Deal(**data)
            model = run_model(deal)
            results.append({**meta, "model": model})
        except Exception:
            results.append({**meta, "model": None})
    return results


# ── Optimizer ─────────────────────────────────────────────────────────────────

@app.post("/api/optimize")
async def api_optimize(req: OptimizeRequest):
    """
    Stateless optimizer — finds deal parameters that maximize/minimize the
    chosen objective subject to constraints. CPU-bound; runs synchronously.
    """
    import asyncio
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(None, run_optimize, req)
    return result
