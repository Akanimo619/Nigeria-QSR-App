FROM python:3.10-slim

# Create a non-root user required by Hugging Face Spaces
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH

WORKDIR $HOME/app

# Install CPU-only PyTorch and Python dependencies
COPY --chown=user backend/requirements.txt ./backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://pytorch.org && \
    pip install --no-cache-dir -r ./backend/requirements.txt

# Copy backend and frontend source folders
COPY --chown=user backend/ ./backend/
COPY --chown=user frontend/ ./frontend/

# Pre-download the DeBERTa-v3 ABSA weights during build so container startup is fast
RUN python -c "from transformers import DebertaV2Tokenizer, AutoModelForSequenceClassification; \
    DebertaV2Tokenizer.from_pretrained('yangheng/deberta-v3-base-absa-v1.1'); \
    AutoModelForSequenceClassification.from_pretrained('yangheng/deberta-v3-base-absa-v1.1')"

WORKDIR $HOME/app/backend

# Hugging Face Spaces routes traffic to port 7860
EXPOSE 7860

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]
