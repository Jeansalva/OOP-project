class GameSession:
    def __init__(self, session_id=1, name="Default Session", 
                 current_stage=1, is_active=True):
        self.id = session_id
        self.name = name
        self.current_stage = current_stage
        self.is_active = is_active
        self.created_at = None