# Dockerfile for Google Cloud Run
# Runs the weekly literature review pipeline

FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all agent scripts
COPY orchestrator_agent.py .
COPY arxiv_agent.py .
COPY reviewer_agent.py .
COPY editor_agent.py .
COPY upload_to_drive.py .
COPY main.py .

# Cloud Run requires port 8080
ENV PORT=8080

CMD ["python", "main.py"]
