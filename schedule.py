import sqlite3
from team import Team
from match import Match

class Schedule:
    def __init__(self, db_cursor, session_id):
        self.cursor = db_cursor
        self.session_id = session_id
    
    #Get all the matches in the schdeule
    def get_all_matches(self):
        self.cursor.execute("""
            SELECT m.match_id, m.round, m.stage, m.team1_id, m.team2_id,
                   m.team1_set1, m.team2_set1, m.team1_set2, m.team2_set2,
                   m.team1_set3, m.team2_set3, m.winner_id, m.status,
                   t1.team_name, t2.team_name, t1.player1, t1.player2, 
                   t2.player1, t2.player2
            FROM matches m
            LEFT JOIN teams t1 ON m.team1_id = t1.team_id
            LEFT JOIN teams t2 ON m.team2_id = t2.team_id
            WHERE m.session_id = ?
            ORDER BY m.stage, m.match_id
        """, (self.session_id,))
        
        matches = []
        for row in self.cursor.fetchall():
            team1 = Team(row[3], row[13], row[15], row[16])
            team2 = Team(row[4], row[14], row[17], row[18])
            
            scores = {
                'set1': {'team1': row[5], 'team2': row[6]},
                'set2': {'team1': row[7], 'team2': row[8]},
                'set3': {'team1': row[9], 'team2': row[10]}
            }
            
            match = Match(
                match_id=row[0],
                round_name=row[1],
                stage=row[2],
                team1=team1,
                team2=team2,
                winner_id=row[11],
                status=row[12],
                scores=scores
            )
            matches.append(match)
        
        return matches
    
    #get the matches by the stage 
    def get_matches_by_stage(self, stage):
        all_matches = self.get_all_matches()
        return [m for m in all_matches if m.stage == stage]
    
    #get the upcoming matches and display the scheduled
    def get_upcoming_matches(self):
        all_matches = self.get_all_matches()
        return [m for m in all_matches if m.status == 'Scheduled']
    
    #get the completed matches and displayed the Completed
    def get_completed_matches(self):
        all_matches = self.get_all_matches()
        return [m for m in all_matches if m.status == 'Completed']
    
    #add another match to schedule
    def add_match(self, round_name, team1_id, team2_id, stage=1):
        try:
            self.cursor.execute("""
                INSERT INTO matches (session_id, round, stage, team1_id, team2_id) 
                VALUES (?, ?, ?, ?, ?)
            """, (self.session_id, round_name, stage, team1_id, team2_id))
            
            match_id = self.cursor.lastrowid
            return {
                "success": True, 
                "message": "Match scheduled successfully",
                "match_id": match_id
            }
        except (ValueError, sqlite3.Error) as e:
            return {
                "success": False,
                "message": f"Failed to schedule match: {str(e)}"
            }
    #get the match by it's id
    def get_match_by_id(self, match_id):
        self.cursor.execute("""
            SELECT m.match_id, m.round, m.stage, m.team1_id, m.team2_id,
                   m.team1_set1, m.team2_set1, m.team1_set2, m.team2_set2,
                   m.team1_set3, m.team2_set3, m.winner_id, m.status,
                   t1.team_name, t2.team_name, t1.player1, t1.player2, 
                   t2.player1, t2.player2
            FROM matches m
            LEFT JOIN teams t1 ON m.team1_id = t1.team_id
            LEFT JOIN teams t2 ON m.team2_id = t2.team_id
            WHERE m.match_id = ? AND m.session_id = ?
        """, (match_id, self.session_id))
        
        row = self.cursor.fetchone()
        if not row:
            return None
        
        team1 = Team(row[3], row[13], row[15], row[16])
        team2 = Team(row[4], row[14], row[17], row[18])
        
        scores = {
            'set1': {'team1': row[5], 'team2': row[6]},
            'set2': {'team1': row[7], 'team2': row[8]},
            'set3': {'team1': row[9], 'team2': row[10]}
        }
        
        return Match(
            match_id=row[0],
            round_name=row[1],
            stage=row[2],
            team1=team1,
            team2=team2,
            winner_id=row[11],
            status=row[12],
            scores=scores
        )
    
    def validate_scores(self, scores):
        #Check each set for negative scores
        for set_name, set_scores in scores.items():
            for team, score in set_scores.items():
                if score < 0:
                    return False, f"{set_name} {team} score cannot be negative"
        
        #Check if set 1 and 2 have valid scores (not both 0)
        if scores['set1']['team1'] == 0 and scores['set1']['team2'] == 0:
            return False, "Set 1 scores cannot both be 0"
        
        if scores['set2']['team1'] == 0 and scores['set2']['team2'] == 0:
            return False, "Set 2 scores cannot both be 0"
        
        #Calculate wins after 2 sets
        team1_wins = (1 if scores['set1']['team1'] > scores['set1']['team2'] else 0) + \
                    (1 if scores['set2']['team1'] > scores['set2']['team2'] else 0)
        team2_wins = (1 if scores['set1']['team2'] > scores['set1']['team1'] else 0) + \
                    (1 if scores['set2']['team2'] > scores['set2']['team1'] else 0)
        
        #If tied after 2 sets, check set 3
        if team1_wins == team2_wins:
            if scores['set3']['team1'] == 0 and scores['set3']['team2'] == 0:
                return False, "Tie after 2 sets! Please enter Set 3 scores."
            
            if scores['set3']['team1'] == scores['set3']['team2']:
                return False, "Set 3 cannot end in a tie"
            
            if scores['set3']['team1'] == 0 or scores['set3']['team2'] == 0:
                return False, "Set 3 scores cannot be 0 in a tie situation"
        
        return True, "Scores are valid"
    
    def update_match_score(self, match_id, scores, standings_manager=None):
        try:
            #Validate the scores
            is_valid, message = self.validate_scores(scores)
            if not is_valid:
                return {"success": False, "message": message}
            
            #Get match details
            self.cursor.execute("""
                SELECT team1_id, team2_id FROM matches 
                WHERE match_id = ? AND session_id = ?
            """, (match_id, self.session_id))
            result = self.cursor.fetchone()
            
            if not result:
                return {"success": False, "message": "Match not found"}
            
            team1_id, team2_id = result
            
            #Calculate the winS
            team1_wins = 0
            team2_wins = 0
            
            if scores['set1']['team1'] > scores['set1']['team2']:
                team1_wins += 1
            elif scores['set1']['team2'] > scores['set1']['team1']:
                team2_wins += 1
            
            if scores['set2']['team1'] > scores['set2']['team2']:
                team1_wins += 1
            elif scores['set2']['team2'] > scores['set2']['team1']:
                team2_wins += 1
            
            if team1_wins == team2_wins:
                if scores['set3']['team1'] > scores['set3']['team2']:
                    team1_wins += 1
                else:
                    team2_wins += 1
            
            winner_id = team1_id if team1_wins > team2_wins else team2_id
            loser_id = team2_id if winner_id == team1_id else team1_id
            
            # Update the match record
            self.cursor.execute("""
                UPDATE matches SET 
                team1_set1 = ?, team2_set1 = ?,
                team1_set2 = ?, team2_set2 = ?,
                team1_set3 = ?, team2_set3 = ?,
                winner_id = ?, status = 'Completed'
                WHERE match_id = ? AND session_id = ?
            """, (
                scores['set1']['team1'], scores['set1']['team2'],
                scores['set2']['team1'], scores['set2']['team2'],
                scores['set3']['team1'], scores['set3']['team2'],
                winner_id, match_id, self.session_id
            ))
            
            # Update team records if standings manager provided
            if standings_manager:
                standings_manager.update_team_record(winner_id, wins_delta=1)
                standings_manager.update_team_record(loser_id, losses_delta=1)
            
            return {
                "success": True, 
                "message": "Score updated successfully",
                "winner_id": winner_id,
                "loser_id": loser_id
            }
            
        except (ValueError, sqlite3.Error) as e:
            return {"success": False, "message": f"Error updating scores: {str(e)}"}
    
    def get_stage_names(self):
        return {
            1: "PRESEASON",
            2: "REGULAR SEASON",
            3: "SEMI-FINALS",
            4: "CHAMPIONSHIP"
        }
    
    def get_stage_progress(self, stage):
        self.cursor.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE stage = ? AND session_id = ? AND status = 'Completed'
        """, (stage, self.session_id))
        completed = self.cursor.fetchone()[0]
        
        self.cursor.execute("""
            SELECT COUNT(*) FROM matches 
            WHERE stage = ? AND session_id = ?
        """, (stage, self.session_id))
        total = self.cursor.fetchone()[0]
        
        return {
            "stage": stage,
            "stage_name": self.get_stage_names().get(stage, f"STAGE {stage}"),
            "completed": completed,
            "total": total,
            "percentage": (completed / total * 100) if total > 0 else 0
        }
    
    def get_todays_matches(self, team_ids=None):
        query = """
            SELECT m.match_id, m.round, m.stage, m.team1_id, m.team2_id,
                   m.status, t1.team_name, t2.team_name
            FROM matches m
            LEFT JOIN teams t1 ON m.team1_id = t1.team_id
            LEFT JOIN teams t2 ON m.team2_id = t2.team_id
            WHERE m.session_id = ? AND m.status = 'Scheduled'
        """
        
        params = [self.session_id]
        
        if team_ids:
            placeholders = ','.join(['?'] * len(team_ids))
            query += f" AND (m.team1_id IN ({placeholders}) OR m.team2_id IN ({placeholders}))"
            params.extend(team_ids * 2)
        
        query += " ORDER BY m.stage, m.match_id"
        
        self.cursor.execute(query, params)
        return self.cursor.fetchall()
    
    #Cancel a match and set status to Cancelled
    def cancel_match(self, match_id):
        try:
            self.cursor.execute("""
                UPDATE matches
                SET status = 'Cancelled'
                WHERE match_id = ? AND session_id = ?
            """, (match_id, self.session_id))
            
            # Commit the change
            import sqlite3
            self.cursor.connection.commit()
            return {"success": True, "message": f"Match {match_id} cancelled successfully"}
        except sqlite3.Error as e:
            return {"success": False, "message": f"Error cancelling match: {str(e)}"}
    
    #Reschedule a match by updating teams and resetting status to 'Scheduled
    def reschedule_match(self, match_id, new_team1_id=None, new_team2_id=None):
        try:
            #Get current match details
            self.cursor.execute("""
                SELECT team1_id, team2_id, status FROM matches
                WHERE match_id = ? AND session_id = ?
            """, (match_id, self.session_id))
            
            match_data = self.cursor.fetchone()
            if not match_data:
                return {"success": False, "message": f"Match {match_id} not found"}
            
            current_team1, current_team2, status = match_data
            
            # Use new teams if provided, otherwise keep current ones
            team1_id = new_team1_id if new_team1_id is not None else current_team1
            team2_id = new_team2_id if new_team2_id is not None else current_team2
            
            #Update match with new teams and reset status
            self.cursor.execute("""
                UPDATE matches
                SET team1_id = ?, team2_id = ?, status = 'Scheduled',
                    team1_set1 = 0, team2_set1 = 0,
                    team1_set2 = 0, team2_set2 = 0,
                    team1_set3 = 0, team2_set3 = 0,
                    winner_id = NULL
                WHERE match_id = ? AND session_id = ?
            """, (team1_id, team2_id, match_id, self.session_id))
            
           #commit the change
            self.cursor.connection.commit()
            return {"success": True, "message": f"Match {match_id} rescheduled successfully"}
        except sqlite3.Error as e:
            return {"success": False, "message": f"Error rescheduling match: {str(e)}"}
    
    def clear_stage_matches(self, stage):
        try:
            self.cursor.execute("""
                DELETE FROM matches 
                WHERE stage = ? AND session_id = ? AND status = 'Scheduled'
            """, (stage, self.session_id))
            
            deleted_count = self.cursor.rowcount
            return {
                "success": True,
                "message": f"Cleared {deleted_count} scheduled matches from stage {stage}"
            }
        except (ValueError, sqlite3.Error) as e:
            return {"success": False, "message": f"Error clearing matches: {str(e)}"}