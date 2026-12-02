FROM python:3.11-slim

WORKDIR /skill
COPY requirements.txt /skill/requirements.txt
RUN pip install --no-cache-dir -r /skill/requirements.txt
COPY . /skill

ENTRYPOINT ["python", "/skill/scripts/build_notes.py", "--input", "/input", "--work", "/app/work", "--output", "/app/output"]
