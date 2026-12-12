from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import APP_NAME, CORS_ORIGINS
from .api.routes import router as api_router
from .websockets.classroom import router as classroom_router

app = FastAPI(
    title=APP_NAME,
    description="backend for RECALL",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(classroom_router)


@app.get("/")
async def root():
    return {"message": "Welcome to RECALL!", "status": "running"}
