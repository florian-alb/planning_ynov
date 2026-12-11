from requests import Session

from server.src.server.models.team_model import Team


class TeamRepository:
    def __init__(self, session: Session):
        self.session = session

    def get(self, team_id):
        return self.session.get(Team, team_id)
