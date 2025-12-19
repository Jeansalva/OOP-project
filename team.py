class Team:
    def __init__(self, team_id, name, player1, player2, 
                 wins=0, losses=0, 
                 status='active', stage_eliminated=0):
        self.id = team_id
        self.name = name
        self.player1 = player1
        self.player2 = player2
        self.wins = wins
        self.losses = losses
        self.status = status
        self.stage_eliminated = stage_eliminated