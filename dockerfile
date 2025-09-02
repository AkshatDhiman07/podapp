# Stage 1: Build dependencies
FROM python:3.10-alpine AS builder

WORKDIR /app

# Install build dependencies for Python packages
RUN apk add --no-cache gcc musl-dev linux-headers libffi-dev openssl-dev

COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Runtime
FROM python:3.10-alpine

WORKDIR /app

# Install runtime dependencies
RUN apk add --no-cache libstdc++

# Copy dependencies from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY app.py .
COPY templates/ ./templates/

EXPOSE 5000

CMD ["python", "app.py"]

