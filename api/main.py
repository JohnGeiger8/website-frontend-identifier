from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="StackDetector API", version="0.1.0")

# Allow local dev from Angular dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/v1/healthz")
def healthz():
    return {"status": "ok"}

# Placeholder route to prove wiring
@app.post("/api/v1/predict")
def predict_placeholder():
    return {"top3": [], "cues": {}, "latency_ms": 0}