# NaijaQSR Intelligence — Multi-Chain Aspect-Based Sentiment Analyzer

An end-to-end Neural NLP and FastAPI competitive intelligence platform that ingests live customer reviews across major Nigerian Quick-Service Restaurant (QSR) apps, decomposes mixed feedback into independent operational service pillars using a DeBERTa-v3 Transformer, and benchmarks brand performance side by side.
Live Demo: [Insert your Render URL here once deployed]

 # The Business Problem

Major Nigerian fast-food chains—such as Chicken Republic, Domino's Pizza Nigeria, Kilimanjaro, and The Place—rely heavily on mobile ordering apps, generating thousands of unstructured Google Play reviews. Standard sentiment dashboards fail QSR operations teams in two ways:
1. Flattening Mixed-Sentiment Feedback: Customers frequently praise food quality while complaining about rider delays or double debits in the same review. Assigning a single global label (Neutral or Negative) hides which department actually needs to act.
2. Lack of Cross-Brand Benchmarking: Operations and digital product managers lack a real-time view of how their customer satisfaction across Food Quality, Delivery & Logistics, Order Accuracy, and App & Payment compares against rival chains.

 # Key Features

• Multi-Chain Live Google Play Ingestion: Pull the newest public reviews simultaneously across Chicken Republic (com.republic.dash.app), Domino's Pizza Nigeria (com.dominos.ng), Kilimanjaro (com.kilimanjaro.kilimeals), and The Place (com.theplaceloyalty.app) with exact timestamps.
• DeBERTa-v3 Aspect-Based Sentiment Engine: Uses contrastive clause splitting paired with yangheng/deberta-v3-base-absa-v1.1 (served via the Hugging Face Inference Router with lexical fallback) to score four operational pillars independently (Positive, Neutral, Negative, or Not Mentioned).
• Brand Experience Scorecards & Pillar Bars: Compares positive vs. negative pillar mentions across competing fast-food chains and visualizes operational bottlenecks.
• Single Review Inspector & CSV Batch Triage: Test individual mixed reviews in real time, upload custom CSV datasets, filter urgent escalations, and export full pillar-tagged reports.

# Methodology & Model Evaluation


1. Data Collection & Contrastive Clause Splitting

Live customer reviews were collected from the Nigerian Google Play Store (country="ng", lang="en") using google-play-scraper across four leading Nigerian QSR mobile apps. To prevent sentiment bleed-over across contrasting clauses (such as "jollof was fresh and tasty, but the rider came 90 minutes late"), reviews are segmented on punctuation and contrastive conjunctions (but, however) before being paired with domain-specific aspect triggers.

2. Baseline vs. Transformer Architecture Progression

• Classical Baseline (TF-IDF + Logistic Regression): Built as a fast initial benchmark on overall review polarity. While lightweight, it collapsed multi-aspect reviews into single global labels.
• Neural Upgrade (DeBERTa-v3 ABSA): Integrated yangheng/deberta-v3-base-absa-v1.1 to evaluate targeted aspect-clause pairs independently, decoupled via Hugging Face's Inference Router (router.huggingface.co) so the production API runs in under 60 MB of RAM.

3. Validation Results

Evaluated across scored Nigerian QSR reviews:
• Aspect-Level Accuracy: 86.26% across 131 mentioned operational aspects (0.90 F1-score on Negative, 0.91 F1-score on Positive, 0.88 weighted F1).
• Cross-Model Consistency: 91.38% agreement (106/116 aspects) with the supervised TF-IDF baseline on single-polarity reviews (92.7% on Delivery, 91.3% on App & Payment).

4. Real-World Mixed-Sentiment Case Study (Why ABSA Wins)

Chain: Kilimanjaro (Kilimeals)
Review: "The delivery price is too much! I feel like it shouldn't be fixed... Overall the app is really good, there were glitches sometimes ago other than that perfect and it is because of the delivery price this isn't a 5star."
• TF-IDF Baseline Prediction: Neutral (positive and negative signals canceled out, hiding both insights)
• DeBERTa-v3 ABSA Output: Delivery & Logistics: Negative | App & Payment: Positive

# Tech Stack

• Deep Learning & NLP: Hugging Face Inference Router (yangheng/deberta-v3-base-absa-v1.1), Scikit-Learn (baseline validation)
• Backend & Scraping: Python 3.12, FastAPI, Uvicorn, HTTPX, Pydantic, Pandas, NumPy, google-play-scraper
• Frontend: Vanilla HTML5, CSS3, JavaScript (Fetch API, dynamic DOM rendering, client-side CSV export)
• Deployment: Render Web Service (Python 3 native runtime)

# API Endpoints


Method	Endpoint	Description
GET
	/api/health	Returns API status, configured Transformer model name, and tracked QSR pillars.
POST
	/analyze-single	Decomposes a single customer review into per-pillar sentiments, confidence scores, and support routing.
GET
	/fetch-chains	Pulls newest Google Play reviews for selected QSR app_ids and returns brand comparisons + scored rows.
POST
	/analyze-csv	Batch-scores uploaded .csv review files (up to 150 rows) and outputs downloadable pillar reports.

API EndpointsExport to Sheets

# Future Improvements

• Fine-tune DeBERTa-v3 with LoRA on a larger manually annotated Nigerian Pidgin and local food corpus.
• Add Lagos neighborhood entity extraction (Lekki, Ikeja, Yaba, Surulere, Ajah, Victoria Island) to surface outlet-level complaint hotspots.
