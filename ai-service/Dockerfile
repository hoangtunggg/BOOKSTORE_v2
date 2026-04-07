FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip with extended timeout
RUN pip install --upgrade pip

COPY requirements.txt .

# Install with extended timeout and retries
RUN pip install --no-cache-dir --timeout 120 --retries 3 -r requirements.txt

COPY . .

EXPOSE 8000
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
