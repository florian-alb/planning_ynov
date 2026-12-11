from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from server.src.server.core.database import get_session

SessionDependency = Annotated[AsyncSession, Depends(get_session)]
