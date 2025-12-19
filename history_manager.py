import sqlite3
from team import Team

class HistoryManager:
    def __init__(self, db_cursor, session_id):
        self.cursor = db_cursor
        self.session_id = session_id
    
    #Recoding the each tournament completion
    def record_tournament_completion(self, tournament_data):
        try:
            self.cursor.execute("""
                INSERT INTO tournament_history 
                (session_id, tournament_name, champion_id, champion_name,
                 runner_up_id, runner_up_name, total_teams, total_matches)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                self.session_id,
                tournament_data.get('tournament_name'),
                tournament_data.get('champion_id'),
                tournament_data.get('champion_name'),
                tournament_data.get('runner_up_id'),
                tournament_data.get('runner_up_name'),
                tournament_data.get('total_teams'),
                tournament_data.get('total_matches')
            ))
            return {"success": True, "message": "Tournament history recorded"}
        except (ValueError, KeyError, sqlite3.Error) as e:
            return {"success": False, "message": f"Error recording history: {str(e)}"}
    
    #Get the tournament history
    def get_tournament_history(self, session_id=None):
        if session_id:
            self.cursor.execute("""
                SELECT h.*, s.session_name,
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
                SELECT h.*, s.session_name,
                       t1.player1 as champion_player1, t1.player2 as champion_player2,
                       t2.player1 as runner_up_player1, t2.player2 as runner_up_player2
                FROM tournament_history h
                LEFT JOIN game_sessions s ON h.session_id = s.session_id
                LEFT JOIN teams t1 ON h.champion_id = t1.team_id
                LEFT JOIN teams t2 ON h.runner_up_id = t2.team_id
                ORDER BY h.history_id DESC
            """)
        
        return self.cursor.fetchall()
    
    #Get the tournament deatils for history
    def get_tournament_details(self, history_id):
        self.cursor.execute("""
            SELECT h.*, s.session_name,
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
        """, (result[1],))  # session_id
        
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
    
    #Get the champion stats from the tournament history
    def get_championship_stats(self):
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
            SELECT tournament_name, champion_name, end_date
            FROM tournament_history
            WHERE champion_name IS NOT NULL
            ORDER BY end_date DESC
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