FROM python:3.11-slim

WORKDIR /app

RUN pip install fastapi uvicorn pydantic

COPY mock_ats.py .

EXPOSE 8002

CMD ["uvicorn", "mock_ats:app", "--host", "0.0.0.0", "--port", "8002"]
