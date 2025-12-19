class Match:
    def __init__(self, match_id, round_name, stage, 
                 team1, team2, winner_id=None,
                 status='Scheduled', scores=None):
        self.id = match_id
        self.round = round_name
        self.stage = stage
        self.team1 = team1
        self.team2 = team2
        self.winner_id = winner_id
        self.status = status
        self.scores = scores or {
            'set1': {'team1': 0, 'team2': 0},
            'set2': {'team1': 0, 'team2': 0},
            'set3': {'team1': 0, 'team2': 0}
        }