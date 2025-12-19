from team import Team
from match import Match
from schedule import Schedule 

class BracketManager:
    def __init__(self, db_cursor, session_id):
        self.cursor = db_cursor
        self.session_id = session_id
        self.schedule_mgr = Schedule(db_cursor, session_id) 
   
    #Get the bracket matches based on the schedule
    def get_bracket_matches(self):
        return self.schedule_mgr.get_all_matches()
    
    #Get the matches from the schedule per stage
    def get_matches_by_stage(self, stage):
        return self.schedule_mgr.get_matches_by_stage(stage)
    
    #Get the the stage names from the schdeule 
    def get_stage_names(self):
        return self.schedule_mgr.get_stage_names()