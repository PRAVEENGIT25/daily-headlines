FROM python:3.11-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 HF_HOME=/app/.hf

COPY requirements.txt .
# CPU-only PyTorch keeps the image small; the rest comes from requirements.txt
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu \
 && pip install --no-cache-dir -r requirements.txt

# Bake the models into the image so startup is fast and needs no download
RUN python -c "from sentence_transformers import SentenceTransformer as S; S('sentence-transformers/all-MiniLM-L6-v2'); \
from transformers import AutoTokenizer as T, AutoModelForSeq2SeqLM as M; n='sshleifer/distilbart-xsum-12-3'; T.from_pretrained(n); M.from_pretrained(n)"

COPY . .

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
