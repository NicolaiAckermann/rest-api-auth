# Simple FastAPI REST API

## How to run

1. Install dependencies:

    pip install -r requirements.txt

2. Start the server:

    uvicorn main:app --reload

3. Test in Swagger UI:

    Open http://127.0.0.1:8000/docs in your browser.

## Endpoints

- POST /items
- GET /items/{id}
- PUT /items/{id}
- DELETE /items/{id}
- GET /items

Data is stored in data.json and persists across restarts.

No authentication, no database, only the essentials.