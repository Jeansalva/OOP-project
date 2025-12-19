import sqlite3
from standings_manager import StandingsManager
from bracket_manager import BracketManager
from tournament_manager import TournamentManager
from game_session_manager import GameSessionManager
from schedule import Schedule

class BadmintonLeagueDatabase:
    def __init__(self, db_name="badminton_league.db"):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.setup_database()
        
        self.session_manager = GameSessionManager(self.cursor)
        self.current_game_session_id = 1
    
    def setup_database(self):
        self.cursor.executescript("""
            CREATE TABLE IF NOT EXISTS game_sessions (
                session_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_name TEXT NOT NULL,
                current_stage INTEGER DEFAULT 1,
                is_active BOOLEAN DEFAULT 1
            );
            
            CREATE TABLE IF NOT EXISTS teams (
                team_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                team_name TEXT NOT NULL,
                player1 TEXT NOT NULL,
                player2 TEXT NOT NULL,
                wins INTEGER DEFAULT 0,
                losses INTEGER DEFAULT 0,
                elimination_status TEXT DEFAULT 'active',
                stage_eliminated INTEGER DEFAULT 0,
                FOREIGN KEY (session_id) REFERENCES game_sessions(session_id),
                UNIQUE(session_id, team_name)
            );
            
            CREATE TABLE IF NOT EXISTS matches (
                match_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                round TEXT NOT NULL,
                stage INTEGER DEFAULT 1,
                team1_id INTEGER,
                team2_id INTEGER,
                team1_set1 INTEGER DEFAULT 0,
                team2_set1 INTEGER DEFAULT 0,
                team1_set2 INTEGER DEFAULT 0,
                team2_set2 INTEGER DEFAULT 0,
                team1_set3 INTEGER DEFAULT 0,
                team2_set3 INTEGER DEFAULT 0,
                winner_id INTEGER,
                status TEXT DEFAULT 'Scheduled',
                FOREIGN KEY (session_id) REFERENCES game_sessions(session_id),
                FOREIGN KEY (team1_id) REFERENCES teams(team_id),
                FOREIGN KEY (team2_id) REFERENCES teams(team_id)
            );
            
            CREATE TABLE IF NOT EXISTS tournament_history (
                history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                tournament_name TEXT NOT NULL,
                champion_id INTEGER,
                champion_name TEXT,
                runner_up_id INTEGER,
                runner_up_name TEXT,
                total_teams INTEGER,
                total_matches INTEGER,
                FOREIGN KEY (session_id) REFERENCES game_sessions(session_id),
                FOREIGN KEY (champion_id) REFERENCES teams(team_id)
            );
        """)
        
        #Create default session if it doesn't exist
        self.cursor.execute("""
            INSERT OR IGNORE INTO game_sessions (session_id, session_name) 
            VALUES (1, 'Main Tournament')
        """)
        self.conn.commit()
        
        #remove old columns if they exist
        self._migrate_schema()
    
    def _migrate_schema(self):
        try:
            #Check if old columns exist in tournament_history
            self.cursor.execute("PRAGMA table_info(tournament_history)")
            columns = [col[1] for col in self.cursor.fetchall()]
            
            if 'start_date' in columns or 'end_date' in columns or 'created_at' in columns:
                print("Migrating tournament_history table schema...")
                
                try:
                    # Disable foreign key constraints temporarily
                    self.cursor.execute("PRAGMA foreign_keys = OFF")
                    
                    # Create new table with correct schema
                    self.cursor.execute("""
                        CREATE TABLE tournament_history_new (
                            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
                            session_id INTEGER NOT NULL,
                            tournament_name TEXT NOT NULL,
                            champion_id INTEGER,
                            champion_name TEXT,
                            runner_up_id INTEGER,
                            runner_up_name TEXT,
                            total_teams INTEGER,
                            total_matches INTEGER,
                            FOREIGN KEY (session_id) REFERENCES game_sessions(session_id),
                            FOREIGN KEY (champion_id) REFERENCES teams(team_id)
                        )
                    """)

                    self.cursor.execute("""
                        INSERT INTO tournament_history_new 
                        (history_id, session_id, tournament_name, champion_id, champion_name,
                         runner_up_id, runner_up_name, total_teams, total_matches)
                        SELECT history_id, session_id, tournament_name, champion_id, champion_name,
                               runner_up_id, runner_up_name, total_teams, total_matches
                        FROM tournament_history
                    """)
                    
                    # Drop old table and rename new one
                    self.cursor.execute("DROP TABLE tournament_history")
                    self.cursor.execute("ALTER TABLE tournament_history_new RENAME TO tournament_history")
                    
                    # Re-enable foreign key constraints
                    self.cursor.execute("PRAGMA foreign_keys = ON")
                    
                    self.conn.commit()
                    print("Schema migration completed successfully")
                except (sqlite3.Error, OSError) as e:
                    print(f"Migration error: {e}")
                    # If migration fails, delete the old data and recreate with new schema
                    try:
                        self.cursor.execute("PRAGMA foreign_keys = OFF")
                        self.cursor.execute("DROP TABLE IF EXISTS tournament_history_new")
                        self.cursor.execute("DROP TABLE IF EXISTS tournament_history")
                        self.cursor.execute("PRAGMA foreign_keys = ON")
                        self.conn.commit()
                        print("Cleaned up failed migration, will recreate on next start")
                    except (sqlite3.Error, OSError):
                        pass
        except (sqlite3.Error, OSError) as e:
            print(f"Schema check error (non-critical): {e}")
    
    def get_standings_manager(self):
        return StandingsManager(self.cursor, self.current_game_session_id)
    
    def get_bracket_manager(self):
        return BracketManager(self.cursor, self.current_game_session_id)
    
    def get_tournament_manager(self):
        return TournamentManager(self.cursor, self.current_game_session_id)
    
    def get_schedule_manager(self):
        return Schedule(self.cursor, self.current_game_session_id)
    
    def get_session_manager(self):
        return self.session_manager
    
    # --- Team Management ---
    def add_team(self, name, player1, player2):
        try:
            # Validate input
            if not name or not player1 or not player2:
                return {"success": False, "message": "All fields are required"}
            
            # Check for negative numbers in names
            if self._contains_negative_number(name):
                return {"success": False, "message": "Team name cannot be a negative number"}
            if self._contains_negative_number(player1):
                return {"success": False, "message": "Player 1 name cannot be a negative number"}
            if self._contains_negative_number(player2):
                return {"success": False, "message": "Player 2 name cannot be a negative number"}
            
            self.cursor.execute(
                """INSERT INTO teams (session_id, team_name, player1, player2) 
                   VALUES (?, ?, ?, ?)""",
                (self.current_game_session_id, name, player1, player2)
            )
            self.conn.commit()
            return {"success": True, "message": "Team added successfully"}
        except sqlite3.IntegrityError:
            return {"success": False, "message": "Team name already exists in this session"}
    
    def _contains_negative_number(self, text):
        try:
            # Try to convert to float
            num = float(text)
            return num < 0
        except ValueError:
            # Check if text starts with minus sign followed by digits
            stripped = text.strip()
            if stripped.startswith('-') and stripped[1:].isdigit():
                return True
            return False
    
    def get_teams(self):
        return self.get_standings_manager().get_standings()
    
    def get_active_teams(self):
        return self.get_standings_manager().get_active_teams()
    
    # --- Match Management ---
    def add_match(self, round_name, team1_id, team2_id, stage=1):
        # Use the schedule manager instead of direct SQL
        schedule_mgr = self.get_schedule_manager()
        return schedule_mgr.add_match(round_name, team1_id, team2_id, stage)
    
    def get_matches(self):
        # Use the schedule manager instead of bracket manager
        schedule_mgr = self.get_schedule_manager()
        return schedule_mgr.get_all_matches()
    
    def get_upcoming_matches(self):
        schedule_mgr = self.get_schedule_manager()
        return schedule_mgr.get_upcoming_matches()
    
    def get_completed_matches(self):
        schedule_mgr = self.get_schedule_manager()
        return schedule_mgr.get_completed_matches()
    
    def get_match_by_id(self, match_id):
        schedule_mgr = self.get_schedule_manager()
        return schedule_mgr.get_match_by_id(match_id)
    
    def update_match_score(self, match_id, scores):
        # Use the schedule manager with standings manager
        schedule_mgr = self.get_schedule_manager()
        standings_mgr = self.get_standings_manager()
        
        result = schedule_mgr.update_match_score(match_id, scores, standings_mgr)
        
        if result["success"]:
            self.conn.commit()
        
        return result
    
    # Cancel the match that is schedule if it needed
    def cancel_match(self, match_id):
        schedule_mgr = self.get_schedule_manager()
        result = schedule_mgr.cancel_match(match_id)
        
        if result["success"]:
            self.conn.commit()
        
        return result
    
    #Reschedule the match that's have been cancel
    def reschedule_match(self, match_id, new_team1_id=None, new_team2_id=None):
        schedule_mgr = self.get_schedule_manager()
        result = schedule_mgr.reschedule_match(match_id, new_team1_id, new_team2_id)
        
        if result["success"]:
            self.conn.commit()
        
        return result
    
    # --- Tournament Management ---
    def get_current_stage(self):
        return self.get_tournament_manager().get_current_stage()
    
    #Advance the stage- Proceeding to the next stage of the tournament
    def advance_stage(self):
        tournament_mgr = self.get_tournament_manager()
        standings_mgr = self.get_standings_manager()
        result = tournament_mgr.advance_stage(standings_mgr)
        
        if result["success"]:
            self.conn.commit()
            
            # Check if tournament was completed and history should be recorded
            if "Tournament Complete" in result["message"]:
                # Force a manual history check and record
                self._check_and_record_history()
        
        return result
    
    #Check if tournament is completed and record history if needed
    def _check_and_record_history(self):
        try:
            # Check if tournament is completed (not active)
            self.cursor.execute("""
                SELECT is_active FROM game_sessions WHERE session_id = ?
            """, (self.current_game_session_id,))
            result = self.cursor.fetchone()
            
            if result and result[0] == 0:  # Tournament is not active (completed)
                # Check if history already exists for this session
                self.cursor.execute("""
                    SELECT COUNT(*) FROM tournament_history WHERE session_id = ?
                """, (self.current_game_session_id,))
                history_exists = self.cursor.fetchone()[0]
                
                if history_exists == 0:
                    # No history exists, create one
                    self._create_tournament_history()
                    
        except (ValueError, sqlite3.Error) as e:
            print(f"Error checking history: {e}")
    
    #Create the tournament history and get the session info of the tournament
    def _create_tournament_history(self):
        try:
            # Get session info
            self.cursor.execute("""
                SELECT session_name FROM game_sessions WHERE session_id = ?
            """, (self.current_game_session_id,))
            session_result = self.cursor.fetchone()
            session_name = session_result[0] if session_result else f"Tournament #{self.current_game_session_id}"
            
            # Get champion (team with most wins from active teams)
            self.cursor.execute("""
                SELECT team_id, team_name, player1, player2, wins, losses
                FROM teams 
                WHERE session_id = ? AND elimination_status = 'active'
                ORDER BY wins DESC, losses ASC
                LIMIT 1
            """, (self.current_game_session_id,))
            
            champion_data = self.cursor.fetchone()
            if champion_data:
                champion_id, champion_name = champion_data[0], champion_data[1]
                
                # Get runner-up (other active team or best eliminated team)
                runner_up_id = None
                runner_up_name = None
                
                # First try to find other active team
                self.cursor.execute("""
                    SELECT team_id, team_name 
                    FROM teams 
                    WHERE session_id = ? AND elimination_status = 'active' AND team_id != ?
                    LIMIT 1
                """, (self.current_game_session_id, champion_id))
                runner_up = self.cursor.fetchone()
                
                if runner_up:
                    runner_up_id, runner_up_name = runner_up
                else:
                    # If no other active team, get best eliminated team
                    self.cursor.execute("""
                        SELECT team_id, team_name 
                        FROM teams 
                        WHERE session_id = ? AND elimination_status = 'eliminated'
                        ORDER BY wins DESC, losses ASC
                        LIMIT 1
                    """, (self.current_game_session_id,))
                    runner_up = self.cursor.fetchone()
                    if runner_up:
                        runner_up_id, runner_up_name = runner_up
                
                # Get tournament stats
                self.cursor.execute("""
                    SELECT COUNT(*) FROM teams WHERE session_id = ?
                """, (self.current_game_session_id,))
                total_teams = self.cursor.fetchone()[0]
                
                self.cursor.execute("""
                    SELECT COUNT(*) FROM matches WHERE session_id = ? AND status = 'Completed'
                """, (self.current_game_session_id,))
                total_matches = self.cursor.fetchone()[0]
                
                # Get start date (first match)cand get total matches
                self.cursor.execute("""
                    SELECT COUNT(*) FROM matches WHERE session_id = ?
                """, (self.current_game_session_id,))
                match_count = self.cursor.fetchone()[0]
                
                # Insert history
                self.cursor.execute("""
                    INSERT INTO tournament_history 
                    (session_id, tournament_name, champion_id, champion_name,
                     runner_up_id, runner_up_name, total_teams, total_matches)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.current_game_session_id,
                    session_name,
                    champion_id,
                    champion_name,
                    runner_up_id,
                    runner_up_name,
                    total_teams,
                    match_count
                ))
                
                self.conn.commit()
                print(f"Tournament history recorded for {session_name}")
                
        except (ValueError, sqlite3.Error) as e:
            print(f"Error creating tournament history: {e}")
    
    def are_all_stage_matches_completed(self):
        return self.get_tournament_manager().are_all_stage_matches_completed()
    
    def get_tournament_progress(self):
        return self.get_tournament_manager().get_tournament_progress()
    
    def get_champion(self):
        return self.get_tournament_manager().get_champion()
    
    def reset_current_session(self):
        self.cursor.execute("""
            UPDATE teams SET 
            elimination_status = 'active',
            wins = 0,
            losses = 0,
            stage_eliminated = 0
            WHERE session_id = ?
        """, (self.current_game_session_id,))
        
        self.cursor.execute("""
            DELETE FROM matches WHERE session_id = ?
        """, (self.current_game_session_id,))
        
        self.cursor.execute("""
            UPDATE game_sessions SET 
            current_stage = 1,
            is_active = 1
            WHERE session_id = ?
        """, (self.current_game_session_id,))
        
        self.conn.commit()
        return {"success": True, "message": "Current session reset successfully"}
    
    # --- History Management ---
    def get_tournament_history(self, session_id=None):
        try:
            if session_id:
                self.cursor.execute("""
                    SELECT h.history_id, h.session_id, h.tournament_name, 
                           h.champion_id, h.champion_name,
                           h.runner_up_id, h.runner_up_name, h.total_teams, h.total_matches,
                           s.session_name,
                           t1.player1 as champion_player1, t1.player2 as champion_player2,
                           t2.player1 as runner_up_player1, t2.player2 as runner_up_player2
                    FROM tournament_history h
                    LEFT JOIN game_sessions s ON h.session_id = s.session_id
                    LEFT JOIN teams t1 ON h.champion_id = t1.team_id
                    LEFT JOIN teams t2 ON h.runner_up_id = t2.team_id
                    WHERE h.session_id = ?
                    ORDER BY h.history_id DESC
                """, (session_id,))
            else:
                self.cursor.execute("""
                    SELECT h.history_id, h.session_id, h.tournament_name, 
                           h.champion_id, h.champion_name,
                           h.runner_up_id, h.runner_up_name, h.total_teams, h.total_matches,
                           s.session_name,
                           t1.player1 as champion_player1, t1.player2 as champion_player2,
                           t2.player1 as runner_up_player1, t2.player2 as runner_up_player2
                    FROM tournament_history h
                    LEFT JOIN game_sessions s ON h.session_id = s.session_id
                    LEFT JOIN teams t1 ON h.champion_id = t1.team_id
                    LEFT JOIN teams t2 ON h.runner_up_id = t2.team_id
                    ORDER BY h.history_id DESC
                """)
            
            return self.cursor.fetchall()
        except (ValueError, sqlite3.Error) as e:
            print(f"Error getting tournament history: {e}")
            return []
    #Get the tournament details or information
    def get_tournament_details(self, history_id):
        try:
            self.cursor.execute("""
                SELECT h.history_id, h.session_id, h.tournament_name, 
                       h.champion_id, h.champion_name,
                       h.runner_up_id, h.runner_up_name, h.total_teams, h.total_matches,
                       s.session_name,
                       t1.player1 as champion_player1, t1.player2 as champion_player2,
                       t2.player1 as runner_up_player1, t2.player2 as runner_up_player2
                FROM tournament_history h
                LEFT JOIN game_sessions s ON h.session_id = s.session_id
                LEFT JOIN teams t1 ON h.champion_id = t1.team_id
                LEFT JOIN teams t2 ON h.runner_up_id = t2.team_id
                WHERE h.history_id = ?
            """, (history_id,))
            
            result = self.cursor.fetchone()
            if not result:
                return None
            
            # Get participants
            self.cursor.execute("""
                SELECT team_name FROM teams 
                WHERE session_id = ?
            """, (result[1],))  # result[1] is session_id
            
            participants = [row[0] for row in self.cursor.fetchall()]
            
            return {
                'history_id': result[0],
                'tournament_name': result[2],
                'session_name': result[9],
                'champion': {
                    'id': result[3],
                    'name': result[4],
                    'player1': result[10],
                    'player2': result[11]
                },
                'runner_up': {
                    'id': result[5],
                    'name': result[6],
                    'player1': result[12],
                    'player2': result[13]
                },
                'total_teams': result[7],
                'total_matches': result[8],
                'participants': participants
            }
        except (ValueError, sqlite3.Error) as e:
            print(f"Error getting tournament details: {e}")
            return None
    
    def get_championship_stats(self):
        try:
            # Most championships
            self.cursor.execute("""
                SELECT champion_name, COUNT(*) as championships
                FROM tournament_history
                WHERE champion_name IS NOT NULL
                GROUP BY champion_name
                ORDER BY championships DESC
                LIMIT 10
            """)
            most_championships = self.cursor.fetchall()
            
            # Recent champions
            self.cursor.execute("""
                SELECT tournament_name, champion_name, history_id
                FROM tournament_history
                WHERE champion_name IS NOT NULL
                ORDER BY history_id DESC
                LIMIT 5
            """)
            recent_champions = self.cursor.fetchall()
            
            # Tournament count by session
            self.cursor.execute("""
                SELECT s.session_name, COUNT(*) as tournament_count
                FROM tournament_history h
                LEFT JOIN game_sessions s ON h.session_id = s.session_id
                GROUP BY h.session_id, s.session_name
                ORDER BY tournament_count DESC
            """)
            tournaments_by_session = self.cursor.fetchall()
            
            # Total tournaments
            self.cursor.execute("""
                SELECT COUNT(*) FROM tournament_history
            """)
            total_tournaments = self.cursor.fetchone()[0]
            
            return {
                'most_championships': most_championships,
                'recent_champions': recent_champions,
                'tournaments_by_session': tournaments_by_session,
                'total_tournaments': total_tournaments
            }
        except (ValueError, sqlite3.Error) as e:
            print(f"Error getting championship stats: {e}")
            return {
                'most_championships': [],
                'recent_champions': [],
                'tournaments_by_session': [],
                'total_tournaments': 0
            }
    
    #Game Session Management
    def create_new_game_session(self, session_name):
        # Validate session name
        if self._contains_negative_number(session_name):
            raise ValueError("Session name cannot be a negative number")
        
        session_id = self.session_manager.create_new_game_session(session_name)
        self.current_game_session_id = session_id
        self.conn.commit()
        return session_id
    #Get all the game session in the system
    def get_all_game_sessions(self):
        return self.session_manager.get_all_game_sessions()
    
    #Switching the game session 
    def switch_game_session(self, session_id):
        if self.session_manager.switch_game_session(session_id):
            self.current_game_session_id = session_id
            return True
        return False
    
    #Deleting the session and it's history
    def delete_session(self, session_id):
        # Delete related history first
        self.cursor.execute("DELETE FROM tournament_history WHERE session_id = ?", (session_id,))
        self.cursor.execute("DELETE FROM matches WHERE session_id = ?", (session_id,))
        self.cursor.execute("DELETE FROM teams WHERE session_id = ?", (session_id,))
        self.cursor.execute("DELETE FROM game_sessions WHERE session_id = ?", (session_id,))
        
        if self.current_game_session_id == session_id:
            self.current_game_session_id = 1
        
        self.conn.commit()
        return {"success": True, "message": "Session deleted successfully"}
    
    #Manual History Creation (for testing)
    def create_test_history(self):
        try:
            # Get current session info
            self.cursor.execute("""
                SELECT session_name FROM game_sessions WHERE session_id = ?
            """, (self.current_game_session_id,))
            session_result = self.cursor.fetchone()
            session_name = session_result[0] if session_result else f"Tournament #{self.current_game_session_id}"
            
            # Get a team as champion
            self.cursor.execute("""
                SELECT team_id, team_name FROM teams WHERE session_id = ? LIMIT 1
            """, (self.current_game_session_id,))
            champion = self.cursor.fetchone()
            
            if champion:
                champion_id, champion_name = champion
                
                # Get another team as runner-up
                self.cursor.execute("""
                    SELECT team_id, team_name FROM teams 
                    WHERE session_id = ? AND team_id != ? LIMIT 1
                """, (self.current_game_session_id, champion_id))
                runner_up = self.cursor.fetchone()
                
                runner_up_id = runner_up[0] if runner_up else None
                runner_up_name = runner_up[1] if runner_up else None
                
                # Get stats
                self.cursor.execute("SELECT COUNT(*) FROM teams WHERE session_id = ?", (self.current_game_session_id,))
                total_teams = self.cursor.fetchone()[0]
                
                self.cursor.execute("SELECT COUNT(*) FROM matches WHERE session_id = ?", (self.current_game_session_id,))
                total_matches = self.cursor.fetchone()[0]
                
                # Insert test history
                self.cursor.execute("""
                    INSERT INTO tournament_history 
                    (session_id, tournament_name, champion_id, champion_name,
                     runner_up_id, runner_up_name, total_teams, total_matches)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.current_game_session_id,
                    f"{session_name} - Test Tournament",
                    champion_id,
                    champion_name,
                    runner_up_id,
                    runner_up_name,
                    total_teams,
                    total_matches
                ))
                
                self.conn.commit()
                return {"success": True, "message": "Test history created"}
            else:
                return {"success": False, "message": "No teams found to create test history"}
                
        except (ValueError, sqlite3.Error) as e:
            return {"success": False, "message": f"Error creating test history: {str(e)}"}
    
    def close(self):
        if self.conn:
            self.conn.close()