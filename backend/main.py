import io
import os
import re
from pathlib import Path
from typing import List

import httpx
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from google_play_scraper import Sort, reviews as gp_reviews
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
if not FRONTEND_DIR.exists():
    FRONTEND_DIR = BASE_DIR / "frontend"

MODEL_NAME = "yangheng/deberta-v3-base-absa-v1.1"
HF_API_URL = f"https://huggingface.co{MODEL_NAME}"
HF_TOKEN = os.getenv("HF_TOKEN", "")

LABEL_MAP = {
    "Negative": "Negative",
    "Neutral": "Neutral",
    "Positive": "Positive",
    "LABEL_0": "Negative",
    "LABEL_1": "Neutral",
    "LABEL_2": "Positive"
}

QSR_APPS = {
    "com.republic.dash.app": "Chicken Republic (Republic Dash)",
    "com.dominos.ng": "Domino's Pizza Nigeria",
    "com.kilimanjaro.kilimeals": "Kilimanjaro (Kilimeals)",
    "com.theplaceloyalty.app": "The Place Loyalty"
}

ASPECT_CONFIG = {
    "Food Quality": {
        "target_term": "food",
        "keywords": [
            "cold food", "hot food", "fresh", "stale", "burnt", "dry", "soggy",
            "tasty", "tasteless", "delicious", "sweet", "bland", "raw",
            "portion", "small portion", "jollof", "pizza", "shawarma", "meat pie", "spoilt"
        ]
    },
    "Delivery & Logistics": {
        "target_term": "delivery",
        "keywords": [
            "delivery", "rider", "never delivered", "late", "delay", "delayed",
            "slow", "fast", "minutes", "hour", "hours", "arrive", "arrived", "pick my self"
        ]
    },
    "Order Accuracy": {
        "target_term": "order",
        "keywords": [
            "missing", "wrong order", "incomplete", "forgot", "omitted",
            "missing item", "wrong item", "not complete"
        ]
    },
    "App & Payment": {
        "target_term": "app and payment",
        "keywords": [
            "app", "bug", "bugs", "crash", "crashing", "login", "otp", "network",
            "payment", "debited", "refund", "card", "transfer", "checkout", "interface", "discount"
        ]
    }
}

app = FastAPI(title="Nigerian QSR Multi-Chain ABSA & Operations API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SingleReviewRequest(BaseModel):
    text: str
    chain_name: str = "Custom Review"

def query_hf_absa(focused_text: str, target_term: str) -> dict:
    headers = {"Authorization": f"Bearer {HF_TOKEN}"} if HF_TOKEN else {}
    payload = {"inputs": f"[CLS] {focused_text} [SEP] {target_term} [SEP]"}

    try:
        resp = httpx.post(HF_API_URL, headers=headers, json=payload, timeout=20.0)
        if resp.status_code == 200:
            data = resp.json()
            scores = data[0] if isinstance(data, list) and isinstance(data[0], list) else data
            best = max(scores, key=lambda x: x["score"])
            return {
                "sentiment": LABEL_MAP.get(best["label"], "Neutral"),
                "confidence": round(float(best["score"]), 4)
            }
    except Exception:
        pass

    neg_words = {
        "late", "delay", "cold", "bad", "worst", "never", "missing", "wrong",
        "debited", "crash", "bug", "slow", "burnt", "stale", "refund", "much"
    }
    pos_words = {
        "fresh", "tasty", "hot", "fast", "good", "great", "love", "perfect",
        "complete", "smooth", "delicious", "nice"
    }
    tokens = set(re.findall(r"[a-z]+", focused_text.lower()))
    if tokens & neg_words:
        return {"sentiment": "Negative", "confidence": 0.78}
    if tokens & pos_words:
        return {"sentiment": "Positive", "confidence": 0.78}
    return {"sentiment": "Neutral", "confidence": 0.60}

def analyze_aspects(review_text: str) -> dict:
    clauses = [
        c.strip()
        for c in re.split(r"[.!?;]|\bbut\b|\bhowever\b", str(review_text), flags=re.IGNORECASE)
        if c.strip()
    ]
    results = {}

    for aspect_label, cfg in ASPECT_CONFIG.items():
        matching_clauses = [
            c for c in clauses if any(kw in c.lower() for kw in cfg["keywords"])
        ]

        if not matching_clauses:
            results[aspect_label] = {"sentiment": "Not Mentioned", "confidence": 0.0}
            continue

        focused_text = ". ".join(matching_clauses)
        results[aspect_label] = query_hf_absa(focused_text, cfg["target_term"])

    return results

def determine_ops_routing(aspects: dict) -> dict:
    negatives = [asp for asp, info in aspects.items() if info["sentiment"] == "Negative"]
    positives = [asp for asp, info in aspects.items() if info["sentiment"] == "Positive"]

    if "App & Payment" in negatives or "Order Accuracy" in negatives:
        return {
            "priority": "Urgent",
            "desk": "Order Recovery & Refund Ops",
            "action": "Verify debit/missing items & issue immediate voucher or reversal"
        }
    if "Food Quality" in negatives or "Delivery & Logistics" in negatives:
        return {
            "priority": "Elevated",
            "desk": "Outlet QA & Dispatch Team",
            "action": "Flag branch kitchen/rider SLA & follow up with customer"
        }
    if positives and not negatives:
        return {
            "priority": "Low",
            "desk": "Loyalty & Brand Advocacy",
            "action": "Log positive brand mention & trigger loyalty reward"
        }
    return {
        "priority": "Standard",
        "desk": "General Customer Experience",
        "action": "Archive feedback for weekly product & menu review"
    }

def score_review_batch(items: List[dict]) -> dict:
    scored_rows = []
    brand_stats = {}
    aspect_totals = {
        asp: {"Positive": 0, "Neutral": 0, "Negative": 0, "Not Mentioned": 0}
        for asp in ASPECT_CONFIG
    }
    urgent_count = 0

    for item in items:
        text = item["text"]
        chain = item.get("chain_name", "Uploaded Dataset")
        timestamp = item.get("timestamp", "N/A")

        aspects = analyze_aspects(text)
        routing = determine_ops_routing(aspects)

        if routing["priority"] == "Urgent":
            urgent_count += 1

        if chain not in brand_stats:
            brand_stats[chain] = {
                "chain_name": chain,
                "total_reviews": 0,
                "positive_mentions": 0,
                "negative_mentions": 0,
                "urgent_tickets": 0
            }

        brand_stats[chain]["total_reviews"] += 1
        if routing["priority"] == "Urgent":
            brand_stats[chain]["urgent_tickets"] += 1

        for asp, info in aspects.items():
            sent = info["sentiment"]
            aspect_totals[asp][sent] += 1
            if sent == "Positive":
                brand_stats[chain]["positive_mentions"] += 1
            elif sent == "Negative":
                brand_stats[chain]["negative_mentions"] += 1

        scored_rows.append({
            "chain_name": chain,
            "timestamp": timestamp,
            "text": text,
            "food_quality": aspects["Food Quality"]["sentiment"],
            "delivery_logistics": aspects["Delivery & Logistics"]["sentiment"],
            "order_accuracy": aspects["Order Accuracy"]["sentiment"],
            "app_payment": aspects["App & Payment"]["sentiment"],
            "priority": routing["priority"],
            "routed_desk": routing["desk"]
        })

    return {
        "total_analyzed": len(scored_rows),
        "urgent_count": urgent_count,
        "aspect_summary": aspect_totals,
        "brand_comparison": list(brand_stats.values()),
        "results": scored_rows
    }

@app.get("/api/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "aspects": list(ASPECT_CONFIG.keys())}

@app.post("/analyze-single")
def analyze_single(payload: SingleReviewRequest):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Review text cannot be empty.")

    aspects = analyze_aspects(text)
    routing = determine_ops_routing(aspects)

    return {
        "chain_name": payload.chain_name,
        "text": text,
        "aspects": aspects,
        "routing": routing
    }

@app.get("/fetch-chains")
def fetch_chains(
    app_ids: str = "com.republic.dash.app,com.dominos.ng",
    count_per_app: int = 20
):
    selected = [aid.strip() for aid in app_ids.split(",") if aid.strip()]
    if not selected:
        raise HTTPException(status_code=400, detail="Select at least one QSR chain.")

    limit = min(max(count_per_app, 1), 50)
    items = []

    for app_id in selected:
        chain_label = QSR_APPS.get(app_id, app_id)
        try:
            raw, _ = gp_reviews(
                app_id,
                lang="en",
                country="ng",
                sort=Sort.NEWEST,
                count=limit
            )
        except Exception as e:
            raise HTTPException(status_code=502, detail=f"Failed fetching {chain_label}: {str(e)}")

        for r in raw:
            content = (r.get("content") or "").strip()
            if not content:
                continue
            ts = r["at"].strftime("%Y-%m-%d %H:%M:%S") if r.get("at") else "N/A"
            items.append({
                "chain_name": chain_label,
                "timestamp": ts,
                "text": content
            })

    if not items:
        raise HTTPException(status_code=404, detail="No text reviews returned for selected apps.")

    items.sort(key=lambda x: x["timestamp"], reverse=True)
    return score_review_batch(items)

@app.post("/analyze-csv")
async def analyze_csv(file: UploadFile = File(...)):
    if not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    raw_bytes = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {str(e)}")

    text_col = next(
        (c for c in df.columns if c.lower() in ["review", "text", "content", "comment", "feedback"]),
        df.columns[0]
    )
    chain_col = next(
        (c for c in df.columns if c.lower() in ["chain_name", "chain", "brand", "restaurant"]),
        None
    )

    df = df.dropna(subset=[text_col]).head(150)
    items = []
    for _, row in df.iterrows():
        txt = str(row[text_col]).strip()
        if txt:
            items.append({
                "chain_name": str(row[chain_col]) if chain_col and pd.notna(row[chain_col]) else "CSV Upload",
                "timestamp": "CSV Batch",
                "text": txt
            })

    if not items:
        raise HTTPException(status_code=400, detail="No valid review rows found in CSV.")
    return score_review_batch(items)
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

@app.get("/")
def serve_ui():
    return FileResponse(FRONTEND_DIR / "index.html")