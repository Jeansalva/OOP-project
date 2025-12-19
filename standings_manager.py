from team import Team

class StandingsManager:
    def __init__(self, db_cursor, session_id):
        self.cursor = db_cursor
        self.session_id = session_id

   #get the standings of all teams in the session  
    def get_standings(self):
        self.cursor.execute("""
            SELECT team_id, team_name, player1, player2, 
                   wins, losses, elimination_status, stage_eliminated
            FROM teams 
            WHERE session_id = ?
            ORDER BY wins DESC, losses ASC, team_name
        """, (self.session_id,))
        
        teams = []
        for row in self.cursor.fetchall():
            teams.append(Team(*row))
        return teams

   #get only active teams 
    def get_active_teams(self):
        self.cursor.execute("""
            SELECT team_id, team_name, player1, player2, wins, losses, 
                   elimination_status, stage_eliminated
            FROM teams 
            WHERE session_id = ? AND elimination_status = 'active'
            ORDER BY wins DESC, losses ASC
        """, (self.session_id,))
        
        teams = []
        for row in self.cursor.fetchall():
            teams.append(Team(*row))
        return teams
    
    #get team stats by the team id
    def get_team_by_id(self, team_id):
        self.cursor.execute("""
            SELECT team_id, team_name, player1, player2, 
                   wins, losses, elimination_status, stage_eliminated
            FROM teams 
            WHERE team_id = ? AND session_id = ?
        """, (team_id, self.session_id))
        
        row = self.cursor.fetchone()
        if row:
            return Team(*row)
        return None
    
    #update team record after a match
    def update_team_record(self, team_id, wins_delta=0, losses_delta=0):
        if wins_delta:
            self.cursor.execute(
                "UPDATE teams SET wins = wins + ? WHERE team_id = ?",
                (wins_delta, team_id)
            )
        if losses_delta:
            self.cursor.execute(
                "UPDATE teams SET losses = losses + ? WHERE team_id = ?",
                (losses_delta, team_id)
            )
    
    #Eliminate a team from the tournament at a specific stage
    def eliminate_team(self, team_id, stage):
        self.cursor.execute("""
            UPDATE teams SET 
            elimination_status = 'eliminated',
            stage_eliminated = ?
            WHERE team_id = ?
        """, (stage, team_id))