from server.repositories.team_repository import TeamRepository
from server.src.server.core.unit_of_work import UnitOfWork
from server.src.server.schemas.team_schema import TeamRead


class TeamService:
    def __init__(self, team_repo: TeamRepository, unit_of_work: UnitOfWork):
        self.team_repo = team_repo
        self.unit_of_work = unit_of_work

    def get(self, team_id, me) -> TeamRead:
        team = self.team_repo.get(team_id)
        if team is None:
            raise NotFoundError("team", team_id)

        if not can_see_team(me, team):
            raise ForbiddenError()
        return team
