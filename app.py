import customtkinter as ctk
from tkinter import messagebox
from badminton_league_db import BadmintonLeagueDatabase

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

class StandingsTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        self.standings_frame = ctk.CTkScrollableFrame(self.parent)
        self.standings_frame.pack(fill="both", expand=True)
    
    def refresh(self):
        for widget in self.standings_frame.winfo_children():
            widget.destroy()
        
        standings_mgr = self.app.db.get_standings_manager()
        teams = standings_mgr.get_standings()
        
        if not teams:
            ctk.CTkLabel(self.standings_frame, text="No teams registered", 
                        text_color="gray").pack(pady=20)
            return
        
        header = ctk.CTkFrame(self.standings_frame, height=35, fg_color="#2b5797")
        header.pack(fill="x", pady=2)
        
        columns = [("Rank", 50), ("Team", 200), ("Players", 250), 
                  ("W", 80), ("L", 80), ("Status", 150)]
        
        for i, (text, width) in enumerate(columns):
            x_pos = 20 + sum(w for _, w in columns[:i])
            ctk.CTkLabel(header, text=text, text_color="white", 
                        font=ctk.CTkFont(weight="bold")).place(x=x_pos, y=8)
        
        active_teams = [t for t in teams if t.status == 'active']
        eliminated_teams = [t for t in teams if t.status == 'eliminated']
        
        for rank, team in enumerate(active_teams, 1):
            self.create_standing_row(team, rank, "#ffffff", "Active")
        
        for rank, team in enumerate(eliminated_teams, len(active_teams) + 1):
            status_text = f"Eliminated (Stage {team.stage_eliminated})"
            self.create_standing_row(team, rank, "#f8d7da", status_text)
    
    def create_standing_row(self, team, rank, bg_color, status_text):
        row = ctk.CTkFrame(self.standings_frame, height=30, fg_color=bg_color)
        row.pack(fill="x", pady=1)
        
        ctk.CTkLabel(row, text=str(rank), font=ctk.CTkFont(weight="bold")).place(x=20, y=5)
        ctk.CTkLabel(row, text=team.name, font=ctk.CTkFont(weight="bold")).place(x=70, y=5)
        ctk.CTkLabel(row, text=f"{team.player1} & {team.player2}", 
                    text_color="gray").place(x=270, y=5)
        ctk.CTkLabel(row, text=str(team.wins), text_color="green").place(x=520, y=5)
        ctk.CTkLabel(row, text=str(team.losses), text_color="red").place(x=600, y=5)
        
        status_color = "#28a745" if team.status == 'active' else "#dc3545"
        ctk.CTkLabel(row, text=status_text, text_color=status_color).place(x=680, y=5)

class ScheduleTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        controls = ctk.CTkFrame(self.parent)
        controls.pack(fill="x", pady=5, padx=10)
        
        selection_frame = ctk.CTkFrame(controls, fg_color="transparent")
        selection_frame.pack(side="left", padx=5)
        
        self.team1_var = ctk.StringVar(value="Select Team 1")
        self.team2_var = ctk.StringVar(value="Select Team 2")
        
        ctk.CTkLabel(selection_frame, text="Add Match:").pack(anchor="w")
        match_frame = ctk.CTkFrame(selection_frame, fg_color="transparent")
        match_frame.pack()
        
        self.team1_combo = ctk.CTkComboBox(match_frame, variable=self.team1_var, width=150)
        self.team1_combo.pack(side="left", padx=2)
        ctk.CTkLabel(match_frame, text="vs").pack(side="left", padx=5)
        self.team2_combo = ctk.CTkComboBox(match_frame, variable=self.team2_var, width=150)
        self.team2_combo.pack(side="left", padx=2)
        ctk.CTkButton(match_frame, text="Add Match", command=self.add_manual_match, 
                     width=80).pack(side="left", padx=5)
        
        filter_frame = ctk.CTkFrame(controls, fg_color="transparent")
        filter_frame.pack(side="right", padx=5)
        
        ctk.CTkLabel(filter_frame, text="Filter by Stage:").pack(anchor="e")
        self.stage_filter_var = ctk.StringVar(value="All Stages")
        self.stage_combo = ctk.CTkComboBox(filter_frame, variable=self.stage_filter_var,
                                          values=["All Stages", "PRESEASON", "REGULAR SEASON", 
                                                 "SEMI-FINALS", "CHAMPIONSHIP"],
                                          command=self.refresh, width=150)
        self.stage_combo.pack()
        
        self.matches_frame = ctk.CTkScrollableFrame(self.parent)
        self.matches_frame.pack(fill="both", expand=True, padx=10, pady=5)
    
    def refresh(self, event=None):
        for widget in self.matches_frame.winfo_children():
            widget.destroy()
        
        bracket_mgr = self.app.db.get_bracket_manager()
        matches = bracket_mgr.get_bracket_matches()
        
        if not matches:
            ctk.CTkLabel(self.matches_frame, text="No matches scheduled", 
                        text_color="gray").pack(pady=20)
            return
        
        stage_filter = self.stage_filter_var.get()
        stage_mapping = {
            "PRESEASON": 1,
            "REGULAR SEASON": 2,
            "SEMI-FINALS": 3,
            "CHAMPIONSHIP": 4
        }
        
        if stage_filter != "All Stages":
            stage_num = stage_mapping.get(stage_filter, 1)
            filtered_matches = [m for m in matches if m.stage == stage_num]
        else:
            filtered_matches = matches
        
        stages = {}
        for match in filtered_matches:
            stages.setdefault(match.stage, []).append(match)
        
        for stage_num in sorted(stages.keys()):
            stage_names = bracket_mgr.get_stage_names()
            stage_name = stage_names.get(stage_num, f"STAGE {stage_num}")
            
            stage_frame = ctk.CTkFrame(self.matches_frame, fg_color="#e8f5e8")
            stage_frame.pack(fill="x", pady=5, padx=5)
            ctk.CTkLabel(stage_frame, text=stage_name, 
                        font=ctk.CTkFont(weight="bold", size=14)).pack(anchor="w", padx=10, pady=5)
            
            for match in stages[stage_num]:
                self.create_match_display(stage_frame, match)
    
    def create_match_display(self, parent, match):
        frame = ctk.CTkFrame(parent)
        frame.pack(fill="x", pady=5, padx=10)
        
        header_frame = ctk.CTkFrame(frame, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=2)
        
        ctk.CTkLabel(header_frame, text=f"Match #{match.id} - Stage {match.stage}", 
                    font=ctk.CTkFont(weight="bold")).pack(side="left")
        
        status_color = "#28a745" if match.status == "Completed" else "#ffc107"
        ctk.CTkLabel(header_frame, text=match.status, text_color=status_color,
                    font=ctk.CTkFont(weight="bold")).pack(side="right")
        
        if match.status == "Completed":
            self.display_completed_match(frame, match)
        else:
            self.display_upcoming_match(frame, match)
    
    def display_completed_match(self, parent, match):
        content_frame = ctk.CTkFrame(parent, fg_color="transparent")
        content_frame.pack(fill="x", padx=20, pady=5)
        
        scores = match.scores
        score_text = f"({scores['set1']['team1']}-{scores['set1']['team2']}, " \
                    f"{scores['set2']['team1']}-{scores['set2']['team2']}"
        
        if scores['set3']['team1'] > 0 or scores['set3']['team2'] > 0:
            score_text += f", {scores['set3']['team1']}-{scores['set3']['team2']}"
        score_text += ")"
        
        winner_name = match.team1.name if match.winner_id == match.team1.id else match.team2.name
        
        ctk.CTkLabel(content_frame, 
                    text=f"{match.team1.name} {score_text} {match.team2.name}",
                    font=ctk.CTkFont(size=12)).pack(side="left", padx=10)
        
        ctk.CTkLabel(content_frame, text=f"Winner: {winner_name}", 
                    text_color="green", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10)
    
    def display_upcoming_match(self, parent, match):
        main = ctk.CTkFrame(parent, fg_color="transparent")
        main.pack(fill="x", padx=10, pady=5)
        
        #If the match is cancelled, it will show cancelled status with reschedule button to reschedule the match
        if match.status == "Cancelled":
            info_text = f"{match.team1.name} vs {match.team2.name}"
            ctk.CTkLabel(main, text=info_text, 
                        font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            ctk.CTkLabel(main, text="Status: CANCELLED", 
                        text_color="red", font=ctk.CTkFont(weight="bold")).pack(anchor="w", padx=20, pady=5)
            
            reschedule_btn = ctk.CTkButton(main, text="Reschedule", 
                         fg_color="#ffc107")
            reschedule_btn.pack(anchor="w", padx=20, pady=5)
            
            def reschedule_cancelled():
                reschedule_btn.configure(state="disabled")
                self.reschedule_match(match.id)
            
            reschedule_btn.configure(command=reschedule_cancelled)
            return
        
        info_text = f"{match.team1.name} ({match.team1.player1} & {match.team1.player2}) " \
                   f"vs {match.team2.name} ({match.team2.player1} & {match.team2.player2})"
        ctk.CTkLabel(main, text=info_text, 
                    font=ctk.CTkFont(weight="bold")).pack(anchor="w")
        
        score_frame = ctk.CTkFrame(main, fg_color="transparent")
        score_frame.pack(fill="x", padx=20, pady=5)
        
        entries = {}
        
        set1_frame = ctk.CTkFrame(score_frame, fg_color="transparent")
        set1_frame.pack(fill="x", pady=2)
        ctk.CTkLabel(set1_frame, text="Set 1:", width=80).pack(side="left")
        
        entries['set1_team1'] = ctk.CTkEntry(set1_frame, width=60, placeholder_text="Score", validate="key")
        entries['set1_team1'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set1_team1'].pack(side="left", padx=5)
        ctk.CTkLabel(set1_frame, text=match.team1.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        ctk.CTkLabel(set1_frame, text="vs", width=20).pack(side="left")
        entries['set1_team2'] = ctk.CTkEntry(set1_frame, width=60, placeholder_text="Score", validate="key")
        entries['set1_team2'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set1_team2'].pack(side="left", padx=5)
        ctk.CTkLabel(set1_frame, text=match.team2.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        set2_frame = ctk.CTkFrame(score_frame, fg_color="transparent")
        set2_frame.pack(fill="x", pady=2)
        ctk.CTkLabel(set2_frame, text="Set 2:", width=80).pack(side="left")
        
        entries['set2_team1'] = ctk.CTkEntry(set2_frame, width=60, placeholder_text="Score", validate="key")
        entries['set2_team1'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set2_team1'].pack(side="left", padx=5)
        ctk.CTkLabel(set2_frame, text=match.team1.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        ctk.CTkLabel(set2_frame, text="vs", width=20).pack(side="left")
        entries['set2_team2'] = ctk.CTkEntry(set2_frame, width=60, placeholder_text="Score", validate="key")
        entries['set2_team2'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set2_team2'].pack(side="left", padx=5)
        ctk.CTkLabel(set2_frame, text=match.team2.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        set3_frame = ctk.CTkFrame(score_frame, fg_color="transparent")
        ctk.CTkLabel(set3_frame, text="Set 3 (Tie):", width=80).pack(side="left")
        
        entries['set3_team1'] = ctk.CTkEntry(set3_frame, width=60, placeholder_text="Score", validate="key")
        entries['set3_team1'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set3_team1'].pack(side="left", padx=5)
        ctk.CTkLabel(set3_frame, text=match.team1.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        
        ctk.CTkLabel(set3_frame, text="vs", width=20).pack(side="left")
        entries['set3_team2'] = ctk.CTkEntry(set3_frame, width=60, placeholder_text="Score", validate="key")
        entries['set3_team2'].configure(validatecommand=(self.app.register(self.validate_numeric_input), '%P'))
        entries['set3_team2'].pack(side="left", padx=5)
        ctk.CTkLabel(set3_frame, text=match.team2.name, 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=5)
        #initianally hides if it is not need 
        entries['set3_frame'] = set3_frame
        
        #submit score that been entered per set
        def submit_score():
            self.submit_score(match.id, entries)
        
        #cancel the match if it is needed to be cancelled 
        def cancel_match():
            self.cancel_match(match.id)
        
        button_frame = ctk.CTkFrame(main, fg_color="transparent")
        button_frame.pack(pady=5)
        
        ctk.CTkButton(button_frame, text="Submit Score", 
                     command=submit_score).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Cancel Match", 
                     command=cancel_match, fg_color="#ff6b6b").pack(side="left", padx=5)
        
        #check if the score per set 1 and set 2 are tie to show set 3 entrys
        def check_tie(event=None):
            try:
                s1_t1 = entries['set1_team1'].get()
                s1_t2 = entries['set1_team2'].get()
                s2_t1 = entries['set2_team1'].get()
                s2_t2 = entries['set2_team2'].get()
                
                if s1_t1 and s1_t2 and s2_t1 and s2_t2:
                    s1_t1_val = int(s1_t1) if s1_t1 else 0
                    s1_t2_val = int(s1_t2) if s1_t2 else 0
                    s2_t1_val = int(s2_t1) if s2_t1 else 0
                    s2_t2_val = int(s2_t2) if s2_t2 else 0
                    
                    team1_wins = (1 if s1_t1_val > s1_t2_val else 0) + (1 if s2_t1_val > s2_t2_val else 0)
                    team2_wins = (1 if s1_t2_val > s1_t1_val else 0) + (1 if s2_t2_val > s2_t1_val else 0)
                    
                    if team1_wins == 1 and team2_wins == 1:
                        entries['set3_frame'].pack(fill="x", pady=2)
                    else:
                        entries['set3_frame'].pack_forget()
                else:
                    entries['set3_frame'].pack_forget()
            except ValueError:
                entries['set3_frame'].pack_forget()
        
        for entry_key in ['set1_team1', 'set1_team2', 'set2_team1', 'set2_team2']:
            entries[entry_key].bind('<KeyRelease>', check_tie)

    #Validate that input is a non-negative integer and max 15 - Score should not be greater than 15 
    def validate_numeric_input(self, value):
        if value == "":
            return True
        if value == "-":
            return False
        try:
            num = int(value)
            return 0 <= num <= 15
        except ValueError:
            return False
    
    #Validate that score is a non-negative integer - the user cannot enter a negative integer in scores
    def validate_score_entry(self, score_value, set_number, team_name):
        if not score_value:
            return False, f"Set {set_number} {team_name} score is required"
        
        try:
            score = int(score_value)
            if score < 0:
                return False, f"Set {set_number} {team_name} score cannot be negative"
            return True, score
        except ValueError:
            return False, f"Set {set_number} {team_name} must be a valid number"
    
    def submit_score(self, match_id, entries):
        # Validate Set 1 scores
        set1_t1_valid, set1_t1_result = self.validate_score_entry(
            entries['set1_team1'].get(), "1", "Team 1"
        )
        if not set1_t1_valid:
            messagebox.showerror("Error", set1_t1_result)
            return
        
        set1_t2_valid, set1_t2_result = self.validate_score_entry(
            entries['set1_team2'].get(), "1", "Team 2"
        )
        if not set1_t2_valid:
            messagebox.showerror("Error", set1_t2_result)
            return
        
        # Validate Set 2 scores
        set2_t1_valid, set2_t1_result = self.validate_score_entry(
            entries['set2_team1'].get(), "2", "Team 1"
        )
        if not set2_t1_valid:
            messagebox.showerror("Error", set2_t1_result)
            return
        
        set2_t2_valid, set2_t2_result = self.validate_score_entry(
            entries['set2_team2'].get(), "2", "Team 2"
        )
        if not set2_t2_valid:
            messagebox.showerror("Error", set2_t2_result)
            return
        
        # Validate Set 3 scores (can be empty if not needed)
        set3_t1_value = entries['set3_team1'].get()
        set3_t2_value = entries['set3_team2'].get()
        
        if set3_t1_value or set3_t2_value:
            set3_t1_valid, set3_t1_result = self.validate_score_entry(
                set3_t1_value, "3", "Team 1"
            )
            if not set3_t1_valid:
                messagebox.showerror("Error", set3_t1_result)
                return
            
            set3_t2_valid, set3_t2_result = self.validate_score_entry(
                set3_t2_value, "3", "Team 2"
            )
            if not set3_t2_valid:
                messagebox.showerror("Error", set3_t2_result)
                return
            
            set3_t1 = set3_t1_result
            set3_t2 = set3_t2_result
        else:
            set3_t1 = 0
            set3_t2 = 0
        
        # Create scores dictionary with validated values
        scores = {
            'set1': {
                'team1': set1_t1_result,
                'team2': set1_t2_result
            },
            'set2': {
                'team1': set2_t1_result,
                'team2': set2_t2_result
            },
            'set3': {
                'team1': set3_t1,
                'team2': set3_t2
            }
        }
        
        # Check if scores are valid (cannot both be 0)
        if scores['set1']['team1'] == 0 and scores['set1']['team2'] == 0:
            messagebox.showerror("Error", "Set 1 scores cannot both be 0")
            return
        
        if scores['set2']['team1'] == 0 and scores['set2']['team2'] == 0:
            messagebox.showerror("Error", "Set 2 scores cannot both be 0")
            return
        
        # Calculate wins
        team1_wins = (1 if scores['set1']['team1'] > scores['set1']['team2'] else 0) + \
                    (1 if scores['set2']['team1'] > scores['set2']['team2'] else 0)
        team2_wins = (1 if scores['set1']['team2'] > scores['set1']['team1'] else 0) + \
                    (1 if scores['set2']['team2'] > scores['set2']['team1'] else 0)
        
        # Check for tie after 2 sets
        if team1_wins == team2_wins:
            if scores['set3']['team1'] == 0 or scores['set3']['team2'] == 0:
                messagebox.showerror("Error", "Tie after 2 sets! Please enter Set 3 scores.")
                return
            if scores['set3']['team1'] == scores['set3']['team2']:
                messagebox.showerror("Error", "Set 3 cannot end in a tie")
                return
            if scores['set3']['team1'] == 0 and scores['set3']['team2'] == 0:
                messagebox.showerror("Error", "Set 3 scores cannot both be 0")
                return
        
        # Submit the validated scores
        result = self.app.db.update_match_score(match_id, scores)
        
        if result["success"]:
            messagebox.showinfo("Success", result["message"])
            self.app.refresh_all_data()
        else:
            messagebox.showerror("Error", result["message"])
    
    #Cancel the match that is created
    def cancel_match(self, match_id):
        if messagebox.askyesno("Confirm Cancellation", "Are you sure you want to cancel this match?"):
            schedule_mgr = self.app.db.get_schedule_manager()
            schedule_mgr.cancel_match(match_id)
            messagebox.showinfo("Success", "Match cancelled successfully")
            self.app.refresh_all_data()
    
    #Reschedule the match that is cancelled
    def reschedule_match(self, match_id):
        if messagebox.askyesno("Confirm Reschedule", "Are you sure you want to reschedule this match?\nThis will reset all scores."):
            schedule_mgr = self.app.db.get_schedule_manager()
            result = schedule_mgr.reschedule_match(match_id)
            if result["success"]:
                messagebox.showinfo("Success", "Match rescheduled successfully")
                self.app.refresh_all_data()
            else:
                messagebox.showerror("Error", result["message"])
    
    #Manually adding a match between two teams
    def add_manual_match(self):
        t1, t2 = self.team1_var.get(), self.team2_var.get()
        
        if t1 == "Select Team 1" or t2 == "Select Team 2":
            messagebox.showerror("Error", "Please select both teams")
            return
        
        if t1 == t2:
            messagebox.showerror("Error", "Cannot create match with the same team")
            return
        
        standings_mgr = self.app.db.get_standings_manager()
        all_teams = standings_mgr.get_standings()
        teams = {team.name: team.id for team in all_teams}
        
        if t1 not in teams or t2 not in teams:
            messagebox.showerror("Error", "One or both teams not found")
            return
        
        stage = self.app.db.get_current_stage()
        result = self.app.db.add_match(f"Stage {stage}", teams[t1], teams[t2], stage)
        
        if result["success"]:
            messagebox.showinfo("Success", f"Match created (ID: {result['match_id']})")
            self.app.refresh_all_data()
        else:
            messagebox.showerror("Error", "Failed to create match")

    #update the team combos when a new team is added
    def update_team_combos(self):
        standings_mgr = self.app.db.get_standings_manager()
        teams = standings_mgr.get_active_teams()
        team_names = [team.name for team in teams]
        self.team1_combo.configure(values=team_names)
        self.team2_combo.configure(values=team_names)

class TeamsTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        form_frame = ctk.CTkFrame(self.parent, fg_color="#f8f9fa")
        form_frame.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkLabel(form_frame, text="Add New Team", 
                    font=ctk.CTkFont(weight="bold")).pack(pady=5)
        
        input_frame = ctk.CTkFrame(form_frame, fg_color="transparent")
        input_frame.pack(pady=5)
        
        self.team_entry = ctk.CTkEntry(input_frame, placeholder_text="Team Name", width=200)
        self.team_entry.pack(pady=2)
        self.player1_entry = ctk.CTkEntry(input_frame, placeholder_text="Player 1 Name", width=200)
        self.player1_entry.pack(pady=2)
        self.player2_entry = ctk.CTkEntry(input_frame, placeholder_text="Player 2 Name", width=200)
        self.player2_entry.pack(pady=2)
        
        ctk.CTkButton(form_frame, text="Add Team", command=self.add_team,
                     width=100).pack(pady=5)
        
        list_frame = ctk.CTkFrame(self.parent)
        list_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        ctk.CTkLabel(list_frame, text="Registered Teams", 
                    font=ctk.CTkFont(weight="bold")).pack(anchor="w", pady=5)
        
        self.teams_text = ctk.CTkTextbox(list_frame, height=300)
        self.teams_text.pack(fill="both", expand=True)
    
    def validate_name(self, name, field_name):
        #Validate that name is not empty and not a negative number
        if not name or name.strip() == "":
            return False, f"{field_name} cannot be empty"
        
        # Check if it's a negative number
        stripped = name.strip()
        if stripped.startswith('-') and stripped[1:].isdigit():
            return False, f"{field_name} cannot be a negative number"
        
        # Check if it's only numbers
        if stripped.isdigit():
            return False, f"{field_name} cannot be only numbers"
        
        # Check if it starts with a number
        if stripped[0].isdigit():
            return False, f"{field_name} should start with a letter"
        
        return True, "Valid"
    
    #add teams name and players names
    def add_team(self):
        name = self.team_entry.get().strip()
        player1 = self.player1_entry.get().strip()
        player2 = self.player2_entry.get().strip()
        
        # Validate team name
        name_valid, name_msg = self.validate_name(name, "Team name")
        if not name_valid:
            messagebox.showerror("Error", name_msg)
            return
        
        # Validate player 1 name
        player1_valid, player1_msg = self.validate_name(player1, "Player 1 name")
        if not player1_valid:
            messagebox.showerror("Error", player1_msg)
            return
        
        # Validate player 2 name
        player2_valid, player2_msg = self.validate_name(player2, "Player 2 name")
        if not player2_valid:
            messagebox.showerror("Error", player2_msg)
            return
        
        result = self.app.db.add_team(name, player1, player2)
        messagebox.showinfo("Success" if result["success"] else "Error", result["message"])
        
        if result["success"]:
            self.team_entry.delete(0, 'end')
            self.player1_entry.delete(0, 'end')
            self.player2_entry.delete(0, 'end')
            self.app.refresh_all_data()
    
    #Refresh the list of teams displayed
    def refresh(self):
        self.teams_text.delete(1.0, 'end')
        standings_mgr = self.app.db.get_standings_manager()
        teams = standings_mgr.get_standings()
        
        if not teams:
            self.teams_text.insert('end', "No teams registered\n")
            return
        
        for team in teams:
            status_text = "Active" if team.status == 'active' else f"Eliminated (Stage {team.stage_eliminated})"
            record = f"{team.wins}-{team.losses}"
            team_info = f"• {team.name}: {team.player1} & {team.player2} | Record: {record} | Status: {status_text}\n"
            self.teams_text.insert('end', team_info)

class BracketTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.match_buttons = {}  #Store button references for match IDs (+1 everytime you add match)
        self.setup_ui()
    
    def setup_ui(self):
        controls = ctk.CTkFrame(self.parent)
        controls.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkButton(controls, text="Refresh Bracket", 
                     command=self.refresh).pack(side="left", padx=5)
        
        self.bracket_canvas = ctk.CTkCanvas(self.parent, bg="white", highlightthickness=0)
        self.bracket_canvas.pack(fill="both", expand=True, padx=10, pady=5)
    
    #refresh the bracket display
    def refresh(self):
        self.bracket_canvas.delete("all")
        bracket_mgr = self.app.db.get_bracket_manager()
        matches = bracket_mgr.get_bracket_matches()
        
        if not matches:
            self.bracket_canvas.create_text(400, 200, 
                                           text="No matches for bracket", 
                                           font=('Arial', 14), fill='gray')
            return
        
        stages = {}
        for match in matches:
            stages.setdefault(match.stage, []).append(match)
        
        x_start, y_start = 50, 50
        stage_names = bracket_mgr.get_stage_names()
        
        for stage_num in sorted(stages.keys()):
            x = x_start + (stage_num - 1) * 300
            
            stage_name = stage_names.get(stage_num, f"STAGE {stage_num}")
            self.bracket_canvas.create_text(x + 140, y_start - 20, 
                                           text=stage_name, 
                                           font=('Arial', 14, 'bold'))
            
            for i, match in enumerate(stages[stage_num]):
                y = y_start + i * 120
                box_height = 110
                
                self.bracket_canvas.create_rectangle(x, y, x + 280, y + box_height, 
                                                   fill="#f8f9fa", outline="#000000")
                
                #Get scores per set
                scores = match.scores if match.status == "Completed" else {
                    'set1': {'team1': 0, 'team2': 0},
                    'set2': {'team1': 0, 'team2': 0},
                    'set3': {'team1': 0, 'team2': 0}
                }
                
                # Determine font weights based on match status(Bold the winner team)
                if match.status == "Completed":
                    winner = match.team1 if match.winner_id == match.team1.id else match.team2
                    team1_font = ('Arial', 10, 'bold') if winner.id == match.team1.id else ('Arial', 9)
                    team2_font = ('Arial', 10, 'bold') if winner.id == match.team2.id else ('Arial', 9)
                else:
                    team1_font = ('Arial', 9, 'bold')
                    team2_font = ('Arial', 9, 'bold')
                
                # Display Team 1
                self.bracket_canvas.create_text(x + 10, y + 8, 
                                               text=match.team1.name, 
                                               font=team1_font,
                                               anchor='nw', width=260)
                
                # Display Team 2
                self.bracket_canvas.create_text(x + 10, y + 28, 
                                               text=match.team2.name, 
                                               font=team2_font,
                                               anchor='nw', width=260)
                
                # Display scores for all sets
                score_text = f"Set 1: {scores['set1']['team1']}-{scores['set1']['team2']} | " \
                           f"Set 2: {scores['set2']['team1']}-{scores['set2']['team2']}"
                
                if scores['set3']['team1'] > 0 or scores['set3']['team2'] > 0:
                    score_text += f" | Set 3: {scores['set3']['team1']}-{scores['set3']['team2']}"
                
                self.bracket_canvas.create_text(x + 10, y + 48, 
                                               text=score_text, 
                                               font=('Arial', 8),
                                               anchor='nw', width=260)

class TournamentTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        controls = ctk.CTkFrame(self.parent)
        controls.pack(fill="x", pady=5, padx=10)
        
        stage_frame = ctk.CTkFrame(controls, fg_color="#e8f5e8")
        stage_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(stage_frame, text="Stage Management", 
                    font=ctk.CTkFont(weight="bold")).pack(pady=5)
        
        btn_frame = ctk.CTkFrame(stage_frame, fg_color="transparent")
        btn_frame.pack(pady=5)
        
        ctk.CTkButton(btn_frame, text="Advance Stage", 
                     command=self.advance_stage).pack(side="left", padx=5)
        ctk.CTkButton(btn_frame, text="Reset Current Game", 
                     command=self.reset_current_game).pack(side="left", padx=5)
        
        self.tournament_frame = ctk.CTkScrollableFrame(self.parent)
        self.tournament_frame.pack(fill="both", expand=True, padx=10, pady=5)
    
    def refresh(self):
        for widget in self.tournament_frame.winfo_children():
            widget.destroy()
        
        tournament_mgr = self.app.db.get_tournament_manager()
        progress = tournament_mgr.get_tournament_progress()

      #dictionaries for stage names  
        stage_names = {
            1: "PRESEASON",
            2: "REGULAR SEASON",
            3: "SEMI-FINALS",
            4: "CHAMPIONSHIP"
        }
        stage_name = stage_names.get(progress['current_stage'], 
                                   f"Stage {progress['current_stage']}")
        
        progress_card = ctk.CTkFrame(self.tournament_frame, fg_color="#e3f2fd")
        progress_card.pack(fill="x", padx=10, pady=10)
        
        ctk.CTkLabel(progress_card, 
                     text=f"TOURNAMENT PROGRESS - {stage_name}", 
                     font=ctk.CTkFont(weight="bold", size=14)).pack(pady=10)
        
        stats_frame = ctk.CTkFrame(progress_card, fg_color="transparent")
        stats_frame.pack(fill="x", padx=20, pady=10)
        
        stats = [
            ("Active Teams", progress['active_teams'], "#28a745"),
            ("Eliminated Teams", progress['eliminated_teams'], "#dc3545"),
            ("Matches Completed", f"{progress['completed_matches']}/{progress['total_matches']}", "#007bff"),
            ("Tournament Status", "ACTIVE" if progress['is_active'] else "COMPLETED", 
             "#28a745" if progress['is_active'] else "#dc3545")
        ]
        
        for stat_name, stat_value, color in stats:
            frame = ctk.CTkFrame(stats_frame, fg_color="transparent")
            frame.pack(side="left", expand=True)
            ctk.CTkLabel(frame, text=stat_name, 
                        font=ctk.CTkFont(weight="bold")).pack()
            ctk.CTkLabel(frame, text=str(stat_value), 
                        text_color=color, 
                        font=ctk.CTkFont(weight="bold")).pack()
        
        # Display the champion if tournament is already complete
        champion = self.app.db.get_champion()
        if champion:
            champion_frame = ctk.CTkFrame(self.tournament_frame, 
                                         fg_color="#fff3cd", height=120)
            champion_frame.pack(fill="x", padx=10, pady=10)
            champion_frame.pack_propagate(False)
            
            # Champion header
            champion_header = ctk.CTkFrame(champion_frame, fg_color="transparent")
            champion_header.pack(fill="x", pady=5)
            
            ctk.CTkLabel(champion_header, 
                         text="TOURNAMENT CHAMPION", 
                         font=ctk.CTkFont(size=16, weight="bold"), 
                         text_color="#856404").pack()
            
            #Champion team name
            team_name_frame = ctk.CTkFrame(champion_frame, fg_color="transparent")
            team_name_frame.pack(fill="x", pady=5)
            
            ctk.CTkLabel(team_name_frame, text=f"{champion['name']}", 
                         font=ctk.CTkFont(size=18, weight="bold"), 
                         text_color="#856404").pack()
            
            #Champion players
            players_frame = ctk.CTkFrame(champion_frame, fg_color="transparent")
            players_frame.pack(fill="x", pady=2)
            
            ctk.CTkLabel(players_frame, 
                         text=f"Players: {champion['player1']} & {champion['player2']}", 
                         font=ctk.CTkFont(size=14), 
                         text_color="#856404").pack()
            
            #Champion record
            record_frame = ctk.CTkFrame(champion_frame, fg_color="transparent")
            record_frame.pack(fill="x", pady=2)
            
            ctk.CTkLabel(record_frame, 
                         text=f"Record: {champion['wins']} wins - {champion['losses']} losses", 
                         font=ctk.CTkFont(size=12), 
                         text_color="#856404").pack()
    
    #advance the stage of the tournament
    def advance_stage(self):
        if not self.app.db.are_all_stage_matches_completed():
            messagebox.showerror("Error", "Complete all current stage matches first")
            return
        
        result = self.app.db.advance_stage()
        messagebox.showinfo("Success" if result["success"] else "Error", result["message"])
        self.app.refresh_all_data()
    
    def reset_current_game(self):
        if messagebox.askyesno("Confirm Reset", 
                              "Reset current game session? All match data will be cleared but teams will remain."):
            result = self.app.db.reset_current_session()
            messagebox.showinfo("Success", result["message"])
            self.app.refresh_all_data()

class GameSessionsTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        controls = ctk.CTkFrame(self.parent)
        controls.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkButton(controls, text="Refresh Sessions", 
                     command=self.refresh).pack(side="left", padx=5)
        ctk.CTkButton(controls, text="Create New Session", 
                     command=self.create_new_game_dialog).pack(side="left", padx=5)
        
        self.sessions_frame = ctk.CTkScrollableFrame(self.parent)
        self.sessions_frame.pack(fill="both", expand=True, padx=10, pady=5)
    
    def refresh(self):
        for widget in self.sessions_frame.winfo_children():
            widget.destroy()
        
        session_manager = self.app.db.get_session_manager()
        sessions = session_manager.get_all_game_sessions()
        
        if not sessions:
            ctk.CTkLabel(self.sessions_frame, text="No game sessions", 
                        text_color="gray").pack(pady=20)
            return
        
        current_frame = ctk.CTkFrame(self.sessions_frame, fg_color="#e8f5e8")
        current_frame.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkLabel(current_frame, 
                     text=f"Current Session: #{self.app.db.current_game_session_id}", 
                     font=ctk.CTkFont(weight="bold")).pack(pady=5)
        
        for session in sessions:
            session_id, name, stage, is_active = session
            
            session_frame = ctk.CTkFrame(self.sessions_frame, 
                                        fg_color="#f8f9fa" if is_active else "#f8d7da")
            session_frame.pack(fill="x", pady=2, padx=10)
            
            info_frame = ctk.CTkFrame(session_frame, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True, padx=10, pady=5)
            
            status_text = "ACTIVE" if is_active else "COMPLETED"
            status_color = "#28a745" if is_active else "#dc3545"
            
            ctk.CTkLabel(info_frame, text=f"#{session_id}: {name}", 
                        font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            ctk.CTkLabel(info_frame, text=f"Stage: {stage} | Status: {status_text}", 
                        text_color=status_color).pack(anchor="w")
            
            action_frame = ctk.CTkFrame(session_frame, fg_color="transparent")
            action_frame.pack(side="right", padx=10)
            
            if session_id != self.app.db.current_game_session_id:
                ctk.CTkButton(action_frame, text="Switch", width=80,
                            command=lambda sid=session_id: self.switch_game(sid)).pack(side="left", padx=2)
            
            if session_id != 1:
                ctk.CTkButton(action_frame, text="Delete", width=80,
                            command=lambda sid=session_id: self.delete_session(sid),
                            fg_color="#dc3545", hover_color="#c82333").pack(side="left", padx=2)
    
    def create_new_game_dialog(self):
        dialog = ctk.CTkToplevel(self.app)
        dialog.title("Create New Game Session")
        dialog.geometry("400x200")
        dialog.transient(self.app)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = self.app.winfo_x() + (self.app.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.app.winfo_y() + (self.app.winfo_height() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        ctk.CTkLabel(dialog, text="New Game Session", 
                    font=ctk.CTkFont(weight="bold", size=16)).pack(pady=20)
        
        name_var = ctk.StringVar(value=f"Tournament {len(self.app.db.get_all_game_sessions()) + 1}")
        name_entry = ctk.CTkEntry(dialog, textvariable=name_var, width=300)
        name_entry.pack(pady=10)
        
        def create_and_switch():
            session_name = name_var.get().strip()
            if not session_name:
                messagebox.showerror("Error", "Please enter a session name")
                return
            
            #Validate session name - cannot enter a negative number
            if session_name.startswith('-') and session_name[1:].isdigit():
                messagebox.showerror("Error", "Session name cannot be a negative number")
                return
            
            try:
                session_id = self.app.db.create_new_game_session(session_name)
                messagebox.showinfo("Success", f"Created new session: {session_name}")
                dialog.destroy()
                self.app.refresh_all_data()
            except ValueError as ve:
                messagebox.showerror("Error", str(ve))
        
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=20)
        
        ctk.CTkButton(button_frame, text="Create", 
                     command=create_and_switch).pack(side="left", padx=10)
        ctk.CTkButton(button_frame, text="Cancel", 
                     command=dialog.destroy).pack(side="left", padx=10)
    
    def switch_game_dialog(self):
        dialog = ctk.CTkToplevel(self.app)
        dialog.title("Switch Game Session")
        dialog.geometry("500x400")
        dialog.transient(self.app)
        dialog.grab_set()
        
        dialog.update_idletasks()
        x = self.app.winfo_x() + (self.app.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.app.winfo_y() + (self.app.winfo_height() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        ctk.CTkLabel(dialog, text="Select Game Session", 
                    font=ctk.CTkFont(weight="bold", size=16)).pack(pady=10)
        
        sessions = self.app.db.get_all_game_sessions()
        
        sessions_list = ctk.CTkScrollableFrame(dialog, height=250)
        sessions_list.pack(fill="both", expand=True, padx=20, pady=10)
        
        selected_session = ctk.IntVar(value=self.app.db.current_game_session_id)
        
        for session in sessions:
            session_id, name, stage, is_active, created_at = session
            
            session_frame = ctk.CTkFrame(sessions_list)
            session_frame.pack(fill="x", pady=2)
            
            radio = ctk.CTkRadioButton(session_frame, text="", 
                                      variable=selected_session, 
                                      value=session_id)
            radio.pack(side="left", padx=10)
            
            info_frame = ctk.CTkFrame(session_frame, fg_color="transparent")
            info_frame.pack(side="left", fill="x", expand=True)
            
            current_text = " (CURRENT)" if session_id == self.app.db.current_game_session_id else ""
            ctk.CTkLabel(info_frame, text=f"{name}{current_text}", 
                        font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            ctk.CTkLabel(info_frame, text=f"Stage: {stage} | Created: {created_at}", 
                        text_color="gray").pack(anchor="w")
        
        button_frame = ctk.CTkFrame(dialog, fg_color="transparent")
        button_frame.pack(pady=10)
        
        ctk.CTkButton(button_frame, text="Switch", 
                     command=lambda: self.switch_and_close(selected_session.get(), dialog),
                     width=80).pack(side="left", padx=5)
        ctk.CTkButton(button_frame, text="Cancel", 
                     command=dialog.destroy, width=80).pack(side="left", padx=5)
        
    def switch_and_close(self, session_id, dialog):
        if self.switch_game(session_id):
            dialog.destroy()

    #Switching game session
    def switch_game(self, session_id):
        if self.app.db.switch_game_session(session_id):
            messagebox.showinfo("Success", f"Switched to session #{session_id}")
            self.app.refresh_all_data()
            return True
        else:
            messagebox.showerror("Error", "Failed to switch session")
            return False
    
    #Delete a session and all data from the session
    def delete_session(self, session_id):
        if messagebox.askyesno("Confirm Delete", 
                              f"Delete session #{session_id}? This will remove all associated teams and matches."):
            result = self.app.db.delete_session(session_id)
            messagebox.showinfo("Success" if result["success"] else "Error", result["message"])
            self.app.refresh_all_data()

    #Create a new game session if the previous one is complete
    def create_new_game(self):
        self.create_new_game_dialog()

class HistoryTab:
    def __init__(self, parent, app):
        self.parent = parent
        self.app = app
        self.setup_ui()
    
    def setup_ui(self):
        controls = ctk.CTkFrame(self.parent)
        controls.pack(fill="x", pady=5, padx=10)
        
        ctk.CTkButton(controls, text="Refresh History", 
                     command=self.refresh).pack(side="left", padx=5)
        
        ctk.CTkButton(controls, text="View Stats", 
                     command=self.show_stats).pack(side="left", padx=5)
        
        filter_frame = ctk.CTkFrame(controls, fg_color="transparent")
        filter_frame.pack(side="right", padx=5)
        
        ctk.CTkLabel(filter_frame, text="Filter:").pack(side="left", padx=5)
        self.filter_var = ctk.StringVar(value="All Tournaments")
        self.filter_combo = ctk.CTkComboBox(filter_frame, 
                                          variable=self.filter_var,
                                          values=["All Tournaments", "Current Session"],
                                          command=self.refresh,
                                          width=150)
        self.filter_combo.pack(side="left", padx=5)
        
        self.history_frame = ctk.CTkScrollableFrame(self.parent)
        self.history_frame.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.refresh()
    
    def refresh(self, event=None):
        for widget in self.history_frame.winfo_children():
            widget.destroy()
        
        filter_option = self.filter_var.get()
        
        if filter_option == "Current Session":
            history = self.app.db.get_tournament_history(self.app.db.current_game_session_id)
        else:
            history = self.app.db.get_tournament_history()
        
        if not history:
            # Add a message explaining why there's no history
            message_frame = ctk.CTkFrame(self.history_frame)
            message_frame.pack(pady=50, padx=50, fill="both", expand=True)
            
            ctk.CTkLabel(message_frame, text="No tournament history available", 
                        font=ctk.CTkFont(size=16, weight="bold"),
                        text_color="gray").pack(pady=10)
            
            ctk.CTkLabel(message_frame, 
                        text="Tournament history will appear here after a tournament is completed.", 
                        text_color="gray", wraplength=400).pack(pady=5)
            
            return
        
        for record in history:
            self.create_history_card(record)
    
    #create a card for each tounament history record
    def create_history_card(self, record):
        history_id, session_id, tournament_name, champion_id, champion_name, \
        runner_up_id, runner_up_name, total_teams, total_matches, \
        session_name, champ_p1, champ_p2, runner_p1, runner_p2 = record
        
        card = ctk.CTkFrame(self.history_frame, fg_color="#f8f9fa")
        card.pack(fill="x", pady=5, padx=5)
        
        header = ctk.CTkFrame(card, fg_color="#2b5797", height=40)
        header.pack(fill="x")
        header.pack_propagate(False)
        
        title_text = f"{tournament_name} - {session_name}"
        ctk.CTkLabel(header, text=title_text, 
                    text_color="white", 
                    font=ctk.CTkFont(weight="bold")).pack(side="left", padx=10, pady=10)
        
        date_text = f"Tournament #{history_id}"
        ctk.CTkLabel(header, text=date_text, 
                    text_color="white").pack(side="right", padx=10, pady=10)
        
        content = ctk.CTkFrame(card, fg_color="transparent")
        content.pack(fill="x", padx=10, pady=10)
        
        # Champion Display
        champion_frame = ctk.CTkFrame(content, fg_color="#d4edda")
        champion_frame.pack(fill="x", pady=2)
        
        ctk.CTkLabel(champion_frame, text="CHAMPION", 
                    font=ctk.CTkFont(weight="bold"),
                    text_color="#155724").pack(anchor="w", padx=10, pady=5)
        
        champ_info = f"{champion_name}"
        if champ_p1 and champ_p2:
            champ_info += f" ({champ_p1} & {champ_p2})"
        ctk.CTkLabel(champion_frame, text=champ_info,
                    font=ctk.CTkFont(size=14, weight="bold"),
                    text_color="#155724").pack(anchor="w", padx=20, pady=2)
        
        # Runner-up Display
        if runner_up_name:
            runner_frame = ctk.CTkFrame(content, fg_color="#f8d7da")
            runner_frame.pack(fill="x", pady=2)
            
            ctk.CTkLabel(runner_frame, text="RUNNER-UP", 
                        font=ctk.CTkFont(weight="bold"),
                        text_color="#721c24").pack(anchor="w", padx=10, pady=5)
            
            runner_info = f"{runner_up_name}"
            if runner_p1 and runner_p2:
                runner_info += f" ({runner_p1} & {runner_p2})"
            ctk.CTkLabel(runner_frame, text=runner_info,
                        font=ctk.CTkFont(size=12),
                        text_color="#721c24").pack(anchor="w", padx=20, pady=2)
        
        # Tournament Stats
        stats_frame = ctk.CTkFrame(content, fg_color="transparent")
        stats_frame.pack(fill="x", pady=10)
        
        stats = [
            (f"Teams: {total_teams}", "#007bff"),
            (f"Matches: {total_matches}", "#28a745"),
            (f"Session: #{session_id}", "#6c757d")
        ]
        
        for stat_text, color in stats:
            stat_label = ctk.CTkLabel(stats_frame, text=stat_text,
                                     text_color=color)
            stat_label.pack(side="left", padx=10)
        
        # View Details Button
        def view_details():
            self.show_tournament_details(history_id)
        
        ctk.CTkButton(card, text="View Details", 
                     command=view_details, width=100).pack(pady=5)
    
    def show_tournament_details(self, history_id):
        details = self.app.db.get_tournament_details(history_id)
        if not details:
            messagebox.showerror("Error", "Tournament details not found")
            return
        
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(f"Tournament Details: {details['tournament_name']}")
        dialog.geometry("600x500")
        dialog.transient(self.app)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = self.app.winfo_x() + (self.app.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.app.winfo_y() + (self.app.winfo_height() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        # Content
        content = ctk.CTkScrollableFrame(dialog)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Title
        ctk.CTkLabel(content, text=details['tournament_name'], 
                    font=ctk.CTkFont(size=18, weight="bold")).pack(pady=10)
        
        # Session info
        ctk.CTkLabel(content, text=f"Session: {details['session_name']}",
                    text_color="gray").pack()
        
        # Champion
        champ_frame = ctk.CTkFrame(content, fg_color="#d4edda")
        champ_frame.pack(fill="x", pady=10, padx=20)
        
        ctk.CTkLabel(champ_frame, text="🏆 CHAMPION", 
                    font=ctk.CTkFont(weight="bold"),
                    text_color="#155724").pack(pady=5)
        
        ctk.CTkLabel(champ_frame, text=details['champion']['name'],
                    font=ctk.CTkFont(size=16, weight="bold"),
                    text_color="#155724").pack()
        
        if details['champion']['player1'] and details['champion']['player2']:
            champ_players = f"{details['champion']['player1']} & {details['champion']['player2']}"
            ctk.CTkLabel(champ_frame, text=champ_players,
                        text_color="#155724").pack(pady=5)
        
        # Runner-up
        if details['runner_up']['name']:
            runner_frame = ctk.CTkFrame(content, fg_color="#f8d7da")
            runner_frame.pack(fill="x", pady=5, padx=20)
            
            ctk.CTkLabel(runner_frame, text="🥈 RUNNER-UP", 
                        font=ctk.CTkFont(weight="bold"),
                        text_color="#721c24").pack(pady=5)
            
            ctk.CTkLabel(runner_frame, text=details['runner_up']['name'],
                        font=ctk.CTkFont(size=14),
                        text_color="#721c24").pack()
            
            if details['runner_up']['player1'] and details['runner_up']['player2']:
                runner_players = f"{details['runner_up']['player1']} & {details['runner_up']['player2']}"
                ctk.CTkLabel(runner_frame, text=runner_players,
                            text_color="#721c24").pack(pady=5)
        
        # Stats
        stats_frame = ctk.CTkFrame(content, fg_color="#e9ecef")
        stats_frame.pack(fill="x", pady=10, padx=20)
        
        stats_data = [
            ("Total Teams", details['total_teams']),
            ("Total Matches", details['total_matches'])
        ]
        
        for stat_name, stat_value in stats_data:
            stat_row = ctk.CTkFrame(stats_frame, fg_color="transparent")
            stat_row.pack(fill="x", pady=3, padx=10)
            
            ctk.CTkLabel(stat_row, text=stat_name + ":", 
                        font=ctk.CTkFont(weight="bold")).pack(side="left")
            ctk.CTkLabel(stat_row, text=str(stat_value)).pack(side="right")
        
        # Participants
        if details['participants']:
            part_frame = ctk.CTkFrame(content, fg_color="transparent")
            part_frame.pack(fill="x", pady=10, padx=20)
            
            ctk.CTkLabel(part_frame, text="Participants:", 
                        font=ctk.CTkFont(weight="bold")).pack(anchor="w")
            
            participants_list_frame = ctk.CTkFrame(part_frame, fg_color="transparent")
            participants_list_frame.pack(fill="x", anchor="w", pady=5)
            
            for i, participant in enumerate(details['participants'], 1):
                ctk.CTkLabel(participants_list_frame, 
                           text=f"  {i} {participant}",
                           text_color="gray").pack(anchor="w")
    
    def show_stats(self):
        stats = self.app.db.get_championship_stats()
        
        dialog = ctk.CTkToplevel(self.app)
        dialog.title("Championship Statistics")
        dialog.geometry("500x600")
        dialog.transient(self.app)
        dialog.grab_set()
        
        # Center dialog
        dialog.update_idletasks()
        x = self.app.winfo_x() + (self.app.winfo_width() - dialog.winfo_reqwidth()) // 2
        y = self.app.winfo_y() + (self.app.winfo_height() - dialog.winfo_reqheight()) // 2
        dialog.geometry(f"+{x}+{y}")
        
        content = ctk.CTkScrollableFrame(dialog)
        content.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Total tournaments
        ctk.CTkLabel(content, text="📊 CHAMPIONSHIP STATS", 
                    font=ctk.CTkFont(size=16, weight="bold")).pack(pady=10)
        
        total_frame = ctk.CTkFrame(content, fg_color="#e3f2fd")
        total_frame.pack(fill="x", pady=5)
        
        ctk.CTkLabel(total_frame, 
                     text=f"Total Tournaments: {stats['total_tournaments']}",
                     font=ctk.CTkFont(weight="bold")).pack(pady=10)
        
        # Most Championships
        if stats['most_championships']:
            most_frame = ctk.CTkFrame(content, fg_color="#f8f9fa")
            most_frame.pack(fill="x", pady=10)
            
            ctk.CTkLabel(most_frame, text="MOST CHAMPIONSHIPS", 
                        font=ctk.CTkFont(weight="bold")).pack(pady=5)
            
            for team_name, count in stats['most_championships']:
                team_row = ctk.CTkFrame(most_frame, fg_color="transparent")
                team_row.pack(fill="x", pady=2, padx=10)
                
                ctk.CTkLabel(team_row, text=team_name).pack(side="left")
                ctk.CTkLabel(team_row, text=str(count), 
                            text_color="green").pack(side="right")
        
        # Recent Champions
        if stats['recent_champions']:
            recent_frame = ctk.CTkFrame(content, fg_color="#f8f9fa")
            recent_frame.pack(fill="x", pady=10)
            
            ctk.CTkLabel(recent_frame, text="RECENT CHAMPIONS", 
                        font=ctk.CTkFont(weight="bold")).pack(pady=5)
            
            for tournament, champion, date in stats['recent_champions']:
                champ_row = ctk.CTkFrame(recent_frame, fg_color="transparent")
                champ_row.pack(fill="x", pady=2, padx=10)
                
                ctk.CTkLabel(champ_row, text=f"{champion}", 
                            font=ctk.CTkFont(weight="bold")).pack(side="left")
                ctk.CTkLabel(champ_row, text=f"{tournament} ({date})",
                            text_color="gray").pack(side="right")
        
        # Tournaments by Session
        if stats['tournaments_by_session']:
            session_frame = ctk.CTkFrame(content, fg_color="#f8f9fa")
            session_frame.pack(fill="x", pady=10)
            
            ctk.CTkLabel(session_frame, text="TOURNAMENTS BY SESSION", 
                        font=ctk.CTkFont(weight="bold")).pack(pady=5)
            
            for session_name, count in stats['tournaments_by_session']:
                session_row = ctk.CTkFrame(session_frame, fg_color="transparent")
                session_row.pack(fill="x", pady=2, padx=10)
                
                ctk.CTkLabel(session_row, text=session_name).pack(side="left")
                ctk.CTkLabel(session_row, text=str(count), 
                            text_color="blue").pack(side="right")

class BadmintonLeagueApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Badminton League Manager")
        self.geometry("1400x800")
        self.db = BadmintonLeagueDatabase()
        self.setup_ui()
        self.refresh_all_data()
    
    def setup_ui(self):
        header = ctk.CTkFrame(self, height=60)
        header.pack(fill="x", padx=10, pady=10)
        header.pack_propagate(False)
        
        # Center the title using pack with expand
        title_frame = ctk.CTkFrame(header, fg_color="transparent")
        title_frame.pack(expand=True, fill="both")
        
        # Main title
        ctk.CTkLabel(title_frame, text="Men's Doubles Badminton League", 
                    font=ctk.CTkFont(size=22, weight="bold")).pack(pady=(5, 0))
        
        # Subtitle
        ctk.CTkLabel(title_frame, text="Tournament Management System", 
                    font=ctk.CTkFont(size=12), text_color="gray").pack()
        
        # Session controls frame (right side)
        session_frame = ctk.CTkFrame(header, fg_color="transparent")
        session_frame.pack(side="right", padx=20)
        
        ctk.CTkButton(session_frame, text="New Game", width=100,
                     command=self.create_new_game).pack(side="left", padx=5)
        ctk.CTkButton(session_frame, text="Switch Game", width=100,
                     command=self.switch_game_dialog).pack(side="left", padx=5)
        
        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=10)
        
        tab_names = ["Standings", "Schedule", "Teams", "Bracket", "Tournament", "Game Sessions", "History"]
        for tab_name in tab_names:
            self.tabs.add(tab_name)
            
            tab_class_map = {
                "Standings": StandingsTab,
                "Schedule": ScheduleTab,
                "Teams": TeamsTab,
                "Bracket": BracketTab,
                "Tournament": TournamentTab,
                "Game Sessions": GameSessionsTab,
                "History": HistoryTab
            }
            
            tab_class = tab_class_map.get(tab_name)
            if tab_class:
                setattr(self, f"{tab_name.lower().replace(' ', '_')}_tab", 
                       tab_class(self.tabs.tab(tab_name), self))
    
    def refresh_all_data(self):
        self.standings_tab.refresh()
        self.schedule_tab.refresh()
        self.teams_tab.refresh()
        self.bracket_tab.refresh()
        self.tournament_tab.refresh()
        self.game_sessions_tab.refresh()
        self.history_tab.refresh()
        self.schedule_tab.update_team_combos()
    
    def create_new_game(self):
        self.game_sessions_tab.create_new_game()
    
    def switch_game_dialog(self):
        self.game_sessions_tab.switch_game_dialog()

if __name__ == "__main__":
    app = BadmintonLeagueApp()
    app.mainloop()