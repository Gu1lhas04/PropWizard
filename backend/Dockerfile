# força arquitetura correta
FROM python:3.12

WORKDIR /app

# A imagem python:3.12 já traz gcc/libpq e as dependências vêm em wheels (sem apt-get)

# instalar dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# browser do playwright (a lib vem no requirements.txt)
RUN playwright install chromium --with-deps

# copiar o código
COPY . .

# expor a porta que o uvicorn usa
EXPOSE 8082

# aplica as migrações e arranca a API
CMD ["sh", "-c", "python db_migrate.py && uvicorn main:app --host 0.0.0.0 --port 8082"]

