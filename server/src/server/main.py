from fastapi import APIRouter, FastAPI

from server.core.settings import settings
from server.routes.planning_routes import router as planning_router

app = FastAPI()

router = APIRouter(prefix=settings.API_PREFIX)

app.include_router(planning_router)
