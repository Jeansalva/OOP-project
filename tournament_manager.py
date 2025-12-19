from standings_manager import StandingsManager
from schedule import Schedule

class TournamentManager:
    def __init__(self, db_cursor, session_id):
        self.cursor = db_cursor
        self.session_id = session_id
        self.schedule_mgr = Schedule(db_cursor, session_id)
    
    def get_current_stage(self):
        self.cursor.execute("""
            SELECT current_stage FROM game_sessions 
            WHERE session_id = ?
        """, (self.session_id,))
        result = self.cursor.fetchone()
        return result[0] if result else 1
    
    def advance_stage(self, standings_mgr):
        current_stage = self.get_current_stage()
        active_teams = standings_mgr.get_active_teams()
        
        # If we're at stage 4 (Championship) and only 2 teams left, tournament ends
        if current_stage >= 4 and len(active_teams) <= 2:
            # Tournament is ending - record history
            session_name = self.get_session_name()
            champion = self.get_champion()
            
            if champion:
                # Get runner-up
                runner_up_id = None
                runner_up_name = None
                
                # Find the other active team as runner-up
                for team in active_teams:
                    if team.id != champion['id']:
                        runner_up_id = team.id
                        runner_up_name = team.name
                        break
                
                # If no runner-up found in active teams, find from eliminated teams
                if not runner_up_id:
                    self.cursor.execute("""
                        SELECT team_id, team_name 
                        FROM teams 
                        WHERE session_id = ? AND elimination_status = 'eliminated'
                        ORDER BY stage_eliminated DESC, wins DESC
                        LIMIT 1
                    """, (self.session_id,))
                    runner_up = self.cursor.fetchone()
                    if runner_up:
                        runner_up_id, runner_up_name = runner_up
                
                # Get tournament stats
                self.cursor.execute("""
                    SELECT COUNT(*) FROM teams WHERE session_id = ?
                """, (self.session_id,))
                total_teams = self.cursor.fetchone()[0]
                
                self.cursor.execute("""
                    SELECT COUNT(*) FROM matches WHERE session_id = ? AND status = 'Completed'
                """, (self.session_id,))
                total_matches = self.cursor.fetchone()[0]
                
                # Record history
                self.cursor.execute("""
                    INSERT INTO tournament_history 
                    (session_id, tournament_name, champion_id, champion_name,
                     runner_up_id, runner_up_name, total_teams, total_matches)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.session_id,
                    session_name,
                    champion['id'],
                    champion['name'],
                    runner_up_id,
                    runner_up_name,
                    total_teams,
                    total_matches
                ))
            
            # Mark session as inactive
            self.cursor.execute("""
                UPDATE game_sessions 
                SET is_active = 0
                WHERE session_id = ?
            """, (self.session_id,))
            
            return {
                "success": True,
                "message": "🏆 Tournament Complete! Championship finished. Tournament history has been recorded."
            }
        
        # Normal stage advancement
        if len(active_teams) > 2:
            teams_to_eliminate = sorted(
                active_teams, 
                key=lambda t: (t.wins, -t.losses)
            )[:2]
            
            for team in teams_to_eliminate:
                standings_mgr.eliminate_team(team.id, current_stage)
            
            self.cursor.execute("""
                UPDATE game_sessions 
                SET current_stage = current_stage + 1
                WHERE session_id = ?
            """, (self.session_id,))
            
            eliminated_names = [team.name for team in teams_to_eliminate]
            return {
                "success": True,
                "message": f"Stage {current_stage} completed! Eliminated: {', '.join(eliminated_names)}",
                "eliminated_teams": eliminated_names
            }
        else:
            # Only 2 teams left but not at championship stage yet
            self.cursor.execute("""
                UPDATE game_sessions 
                SET current_stage = current_stage + 1
                WHERE session_id = ?
            """, (self.session_id,))
            
            return {
                "success": True,
                "message": f"Stage {current_stage} completed! Only 2 teams remain for championship."
            }
    
    def get_session_name(self):
        """Get the name of the current session"""
        self.cursor.execute("""
            SELECT session_name FROM game_sessions 
            WHERE session_id = ?
        """, (self.session_id,))
        result = self.cursor.fetchone()
        return result[0] if result else f"Tournament #{self.session_id}"
    
    def generate_stage_matches(self, standings_mgr):
        current_stage = self.get_current_stage()
        active_teams = standings_mgr.get_active_teams()
        
        if len(active_teams) < 2:
            return {"success": False, "message": "Need at least 2 teams"}
        
        # Use Schedule to clear matches instead of direct SQL
        self.schedule_mgr.clear_stage_matches(current_stage)
        
        matches_created = 0
        team_count = len(active_teams)
        
        if current_stage >= 4:
            if len(active_teams) != 2:
                return {"success": False, "message": "Championship requires exactly 2 teams"}
            
            # Use Schedule to add match
            result = self.schedule_mgr.add_match(
                "CHAMPIONSHIP", 
                active_teams[0].id, 
                active_teams[1].id, 
                current_stage
            )
            if result["success"]:
                matches_created = 1
        else:
            for i in range(0, team_count, 2):
                if i + 1 < team_count:
                    # Use Schedule to add match
                    result = self.schedule_mgr.add_match(
                        f"Stage {current_stage} - Match {i//2 + 1}", 
                        active_teams[i].id, 
                        active_teams[i + 1].id, 
                        current_stage
                    )
                    if result["success"]:
                        matches_created += 1
        
        return {
            "success": True,
            "message": f"Generated {matches_created} matches for Stage {current_stage}"
        }
    
    def are_all_stage_matches_completed(self):
        current_stage = self.get_current_stage()
        # Use Schedule to check completion
        progress = self.schedule_mgr.get_stage_progress(current_stage)
        return progress["completed"] == progress["total"] and progress["total"] > 0
    
    def get_tournament_progress(self):
        current_stage = self.get_current_stage()
        
        # Get active teams count
        self.cursor.execute("""
            SELECT COUNT(*) FROM teams 
            WHERE session_id = ? AND elimination_status = 'active'
        """, (self.session_id,))
        result = self.cursor.fetchone()
        active_teams = result[0] if result else 0
        
        # Get eliminated teams count
        self.cursor.execute("""
            SELECT COUNT(*) FROM teams 
            WHERE session_id = ? AND elimination_status = 'eliminated'
        """, (self.session_id,))
        result = self.cursor.fetchone()
        eliminated_teams = result[0] if result else 0
        
        # Use Schedule to get match progress
        stage_progress = self.schedule_mgr.get_stage_progress(current_stage)
        
        # Check if tournament is active
        self.cursor.execute("""
            SELECT is_active FROM game_sessions 
            WHERE session_id = ?
        """, (self.session_id,))
        result = self.cursor.fetchone()
        is_active = bool(result[0]) if result else True
        
        return {
            "current_stage": current_stage,
            "active_teams": active_teams,
            "eliminated_teams": eliminated_teams,
            "completed_matches": stage_progress["completed"],
            "total_matches": stage_progress["total"],
            "is_active": is_active
        }
    
    def get_champion(self):
        progress = self.get_tournament_progress()
        
        # Check if tournament is at championship or completed
        if progress["current_stage"] >= 4 and progress["active_teams"] <= 2:
            # Find the team with most wins (champion)
            self.cursor.execute("""
                SELECT team_id, team_name, player1, player2, wins, losses
                FROM teams 
                WHERE session_id = ? AND elimination_status = 'active'
                ORDER BY wins DESC, losses ASC
                LIMIT 1
            """, (self.session_id,))
            
            champion_data = self.cursor.fetchone()
            if champion_data:
                return {
                    "id": champion_data[0],
                    "name": champion_data[1],
                    "player1": champion_data[2],
                    "player2": champion_data[3],
                    "wins": champion_data[4],
                    "losses": champion_data[5]
                }
        return None