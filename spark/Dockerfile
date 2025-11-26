FROM bitnami/spark:latest

USER root

WORKDIR /app

# Install Flask dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

EXPOSE 5000

# Run as root for development (change for production)
USER root

CMD ["python", "app.py"]