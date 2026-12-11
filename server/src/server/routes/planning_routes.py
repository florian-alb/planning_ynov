from fastapi import APIRouter

router = APIRouter(prefix="/plannings", tags=["plannings"])


@router.get("/")
async def get_plannings():
    return {"message": "List of plannings"}
