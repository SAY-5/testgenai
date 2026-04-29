FROM python:3.11-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY testgenai ./testgenai
RUN pip install --no-cache-dir -e . && \
    useradd -m -u 1001 tgen
USER tgen
ENTRYPOINT ["tgen"]
