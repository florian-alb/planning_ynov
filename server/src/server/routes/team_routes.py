from uuid import UUID

from fastapi import APIRouter, Depends

from server.core.unit_of_work import SQLAlchemyUnitOfWork
from server.dependencies.session import SessionDependency
from server.repositories.team_repository import TeamRepository
from server.schemas.team_schema import TeamRead
from server.services.team_service import TeamService

router = APIRouter(prefix="/teams", tags=["teams"], dependencies=[])


def get_team_service(session: SessionDependency):
    return TeamService(
        team_repo=TeamRepository(session),
        unit_of_work=SQLAlchemyUnitOfWork(session),
    )


@router.get("/{team_id}", response_model=TeamRead)
def get_team(
    team_id: UUID,
    service: TeamService = Depends(get_team_service),
    me: Employee = Depends(current_employee),
) -> TeamRead:
    return service.get(team_id, me)
