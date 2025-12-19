class GameSessionManager:
    def __init__(self, db_cursor):
        self.cursor = db_cursor
        self.current_game_session_id = 1
    #create a new session 
    def create_new_game_session(self, session_name="New Tournament"):
        self.cursor.execute(
            "INSERT INTO game_sessions (session_name) VALUES (?)",
            (session_name,)
        )
        self.current_game_session_id = self.cursor.lastrowid
        return self.current_game_session_id
    
    #Get the all game session- to show all the game session in the system
    def get_all_game_sessions(self):
        self.cursor.execute("""
            SELECT session_id, session_name, current_stage, is_active
            FROM game_sessions
            ORDER BY session_id DESC
        """)
        return self.cursor.fetchall()
    
    #Switching the game session
    def switch_game_session(self, session_id):
        self.cursor.execute(
            "SELECT session_id FROM game_sessions WHERE session_id = ?",
            (session_id,)
        )
        if self.cursor.fetchone():
            self.current_game_session_id = session_id
            return True
        return False
    
    #Deleting a game session if needed
    def delete_session(self, session_id):
        if session_id == 1:
            return {"success": False, "message": "Cannot delete default session"}
        
        self.cursor.execute("DELETE FROM matches WHERE session_id = ?", (session_id,))
        self.cursor.execute("DELETE FROM teams WHERE session_id = ?", (session_id,))
        self.cursor.execute("DELETE FROM game_sessions WHERE session_id = ?", (session_id,))
        
        if self.current_game_session_id == session_id:
            self.current_game_session_id = 1
        
        return {"success": True, "message": "Session deleted successfully"}