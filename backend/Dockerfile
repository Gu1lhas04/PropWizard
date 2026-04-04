# força arquitetura correta
FROM python:3.12

WORKDIR /app

# dependências necessárias para libs Python como psycopg2, google-auth, etc.
RUN apt-get update && apt-get install -y \
    gcc \
    libpq-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# instalar playwright e browsers necessários
RUN pip install playwright && playwright install chromium --with-deps

# copiar o código
COPY . .

# expor a porta que o uvicorn usa
EXPOSE 8082

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8082"]

