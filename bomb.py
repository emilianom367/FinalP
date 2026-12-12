# FinalP

# CSC 102 Defuse the Bomb Project
# Main program
# Team: Matthew, Aiden, Emiliano

"""CSC 102 · Team Gourd · Defuse the Bomb."""

import argparse
import math
import random
import time
import tkinter as tk
from tkinter import ttk
from control_panel import PanelDiagram, draw_explosion, draw_signal

from bomb_audio import Sounds
import bomb_configs as config

BG = "#101820"
AMBER = "#ffcc72"
PANEL = "#233848"
LEVELS = {
    "Easy": (300, "Numbered wire directions • retry allowed"),
    "Medium": (240, "Guided wires • retry allowed"),
    "Hard": (180, "Guided wires • one wire attempt"),
}
MODULES = ("KEYPAD", "SWITCHES", "WIRES")
WEIGHTS = (8, 4, 2, 1)
WIRE_WEIGHTS = (16, *WEIGHTS)
GUIDE = (
    ("1  /  KEYPAD", "Read the four bits from left to right. Their weights are 8, 4, 2, 1. "
     "For 1010, add 8 + 2. Enter 10, then press #. Use * to erase."),
    ("2  /  SWITCHES", "Start at 8 and move right. If a weight fits, set its switch up and subtract it. "
     "For 6, skip 8, use 4 and 2, then skip 1. Set 0110 and press the round button."),
    ("3  /  WIRES", "There are five numbered wires. Follow each plug’s In or Out goal. "
     "Each wire has two ends. Unplug one end of that wire to change its state."),
)
PRACTICE = (
    "1010 means 8 + 2 = 10. Press 1, 0, then #.",
    "6 means 4 + 2 = 0110. Set 2 and 3 up, 1 and 4 down, then submit.",
    "A means 10 = 1010. Unplug 1 and 3, leave 2 and 4 plugged in, then submit.",
)
TEXT = "#f0f5fa"
MUTED = "#b7cadb"
GREEN = "#7cf6be"
RED = "#ff9797"
TITLES = ("Binary to decimal", "Decimal to binary", "Hexadecimal to binary")
HINTS = (
    "Add the numbers beneath the lit bits. Ignore every 0.",
    "Start at 8 and move right. If a weight fits, use 1 and subtract it. Otherwise use 0.",
    "Find the letter in the hex chart, then build that number with the four wire weights.",
)
INTRO = (
    "Enter the decimal value of the binary number.",
    "Set the four switches to the binary value.",
    "Match the goal shown for each numbered plug.",
)


class Game:
    def __init__(self, root):
        self.root = root
        self.root.title("Defuse the Bomb! · Team Gourd")
        self.root.configure(bg=BG)
        width = min(800, self.root.winfo_screenwidth())
        height = min(590, max(240, self.root.winfo_screenheight() - 48))
        self.root.geometry(f"{width}x{height}")
        self.root.bind("<F11>", lambda event: root.attributes("-fullscreen", not root.attributes("-fullscreen")))
        self.root.bind("<Escape>", lambda event: root.attributes("-fullscreen", False))
        self.text_width = min(570, max(220, width - 54))
        self.level = "Easy"
        self.team_mode = False
        self.submit_light = False
        self.root.bind("<Key>", self.keyboard)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.sounds = Sounds(config.SOUND)
        self.hardware = config.RPi
        if self.hardware:
            self.root.attributes("-fullscreen", True)
        self.phase = 0
        self.active = False
        self.practice = False
        toolbar = tk.Frame(root, bg=PANEL)
        toolbar.pack(fill="x")
        self.clock = tk.Label(toolbar, font=("TkFixedFont", 15, "bold"), bg=PANEL, fg=GREEN)
        self.clock.pack(side="left", padx=8)
        self.progress = tk.Label(root, bg=BG, fg=AMBER, font=("TkFixedFont", 10), pady=2)
        self.progress.pack(fill="x")
        theme = ttk.Style(root)
        theme.configure("Mission.Horizontal.TProgressbar", troughcolor=PANEL,
                        background=GREEN, borderwidth=0)
        self.gauge = ttk.Progressbar(root, maximum=config.COUNTDOWN, style="Mission.Horizontal.TProgressbar")
        self.gauge.pack(fill="x", padx=8, pady=2)
        self.start_panel = tk.Frame(root, bg=PANEL)
        self.start_panel.pack(fill="x")
        self.menu_prompt = tk.Label(self.start_panel, bg=PANEL, fg=AMBER,
                                    font=("TkDefaultFont", 15, "bold"))
        self.menu_prompt.pack(pady=4)
        area = tk.Frame(root, bg=BG)
        area.pack(expand=True, fill="both")
        self.scroll_area = area
        self.viewport = tk.Canvas(area, bg=BG, highlightthickness=0)
        scroll = ttk.Scrollbar(area, orient="vertical", command=self.viewport.yview)
        scroll.pack(side="right", fill="y")
        self.viewport.pack(side="left", expand=True, fill="both")
        self.viewport.configure(yscrollcommand=scroll.set)
        self.body = tk.Frame(self.viewport, bg=BG)
        self.body_window = self.viewport.create_window(0, 0, window=self.body, anchor="nw")
        self.viewport.bind("<Configure>", lambda event: self.viewport.itemconfigure(
            self.body_window, width=event.width
        ))
        self.body.bind("<Configure>", lambda event: self.viewport.configure(
            scrollregion=self.viewport.bbox("all")
        ))
        for key, direction in (("<Up>", -1), ("<Down>", 1), ("<Button-4>", -1), ("<Button-5>", 1)):
            root.bind(key, lambda event, steps=direction: self.viewport.yview_scroll(steps, "units"))
        root.bind("<MouseWheel>", lambda event: self.viewport.yview_scroll(
            -1 if event.delta > 0 else 1, "units"
        ))
        self.root.after(50, self.update)
        self.briefing()

    def action(self, text, command):
        button = tk.Button(self.body, text=text, command=lambda: self.menu_action(command), padx=16, pady=5)
        button.pack(pady=4)
        return button

    def menu_action(self, command):
        self.sounds.play("beep")
        command()

    def briefing(self):
        self.active = False
        self.show_menu("mode", "Welcome to Defuse the Bomb!", "PRESS 1 OR 2 TO CHOOSE")
        self.menu_card("1", "One player", "The game shows instructions and hints.",
                       lambda: self.select_mode(False))
        self.menu_card("2", "Two players", "One works the panel. The other uses the printed manual.",
                       lambda: self.select_mode(True))

    def show_menu(self, stage, title, prompt):
        self.menu_stage = stage
        self.waiting_for_start = True
        self.menu_keys_down = self.panel_keys()
        self.clear()
        self.progress.configure(text=title)
        self.menu_prompt.configure(text=prompt)
        self.start_panel.pack(fill="x", before=self.scroll_area)

    def menu_card(self, key, title, description, command):
        card = tk.Button(
            self.body, text=f"{key}  {title}\n{description}\nPress {key} to choose",
            command=command, bg=PANEL, fg=TEXT, activebackground=BG,
            activeforeground=TEXT, font=("TkDefaultFont", 11, "bold"),
            wraplength=self.text_width, justify="left", anchor="w", padx=9, pady=4
        )
        card.pack(fill="x", padx=8, pady=3)

    def select_mode(self, team):
        self.sounds.play("beep")
        self.team_mode = team
        if team:
            self.show_difficulty()
        else:
            self.guide()

    def show_difficulty(self):
        self.show_menu("difficulty", "Choose difficulty", "PRESS 1, 2, OR 3 TO BEGIN")
        descriptions = (
            ("Binary wire pattern", "Decimal wire code", "Hex wire code · one attempt")
            if self.team_mode else tuple(description for _, description in LEVELS.values())
        )
        for index, ((level, (seconds, _)), description) in enumerate(
            zip(LEVELS.items(), descriptions), start=1
        ):
            self.menu_card(str(index), level, f"{seconds // 60} min · {description}",
                           lambda name=level: self.select_level(name))

    @property
    def guided(self):
        return self.practice or not self.team_mode

    def select_level(self, level):
        self.sounds.play("beep")
        self.level = level
        self.restart()

    def panel_keys(self):
        if not self.hardware:
            return set()
        return {str(key) for key in config.component_keypad.pressed_keys}

    def menu_key(self, key):
        if self.menu_stage == "mode" and key in ("1", "2"):
            self.select_mode(key == "2")
        elif self.menu_stage == "guide" and key == "0":
            self.sounds.play("beep")
            self.show_difficulty()
        elif self.menu_stage == "difficulty" and key in ("1", "2", "3"):
            self.select_level(tuple(LEVELS)[int(key) - 1])

    def guide(self):
        self.show_menu("guide", "How to play · One player", "PRESS 0 WHEN READY")
        for title, example in GUIDE:
            self.label(title, 13, GREEN)
            self.label(example, 11, TEXT)
        self.label("To label your plugs, reach Wires in Practice. Pull one plug, see which card "
                   "changes, reconnect it, and label it with that number. Use numbers over colors.",
                   11, AMBER)
        self.action("Practice without a timer", lambda: self.restart(practice=True))
        self.action("Back to player selection", self.briefing)

    def restart(self, practice=False):
        self.waiting_for_start = False
        self.start_panel.pack_forget()
        self.practice = practice
        self.phase = 0
        self.completed = 0
        self.wrong_answers = 0
        self.submissions = [None] * len(MODULES)
        self.remaining = LEVELS[self.level][0]
        self.gauge.configure(maximum=self.remaining)
        self.previous_seconds = None
        self.show_time(self.remaining)
        self.targets = (10, 6, 17) if practice else (
            random.randrange(15), random.randrange(1, 16), random.randrange(1, 32)
        )
        self.bits = [0] * (len(WIRE_WEIGHTS) if self.phase == 2 else len(WEIGHTS))
        self.keys_down = set()
        self.button_down = False
        self.show_intro()

    def label(self, text, size, color=TEXT):
        widget = tk.Label(self.body, text=text, font=("TkDefaultFont", size),
                          bg=BG, fg=color, justify="center", wraplength=self.text_width)
        widget.pack(pady=2)
        return widget

    def clear(self):
        self.viewport.yview_moveto(0)
        for item in self.body.winfo_children():
            item.destroy()

    def show_intro(self):
        self.active = False
        self.clear()
        self.progress.configure(text="    /    ".join(
            f"{index + 1} {name}" + (" ✓" if index < self.phase else " ◀" if index == self.phase else "")
            for index, name in enumerate(MODULES)
        ))
        self.label("BEGIN THE FINAL PHASE" if self.phase == 2 else f"PHASE {self.phase + 1} BEGIN", 30, AMBER).pack_configure(pady=(12, 4))
        self.label(TITLES[self.phase], 24)
        if self.guided:
            self.label(INTRO[self.phase], 16, MUTED)
        if self.completed:
            self.label(f"{MODULES[self.phase - 1]} solved", 14, GREEN)
        self.label("Practice · unlimited time" if self.practice else "Timer paused during phase intro.", 12, MUTED)
        self.root.after(2200, self.start_phase)

    def start_phase(self):
        self.clear()
        self.entry = ""
        self.bits = [0] * (len(WIRE_WEIGHTS) if self.phase == 2 else len(WEIGHTS))
        if self.hardware:
            self.keys_down = set(config.component_keypad.pressed_keys)
            self.button_down = bool(config.component_button_state.value)
            self.read_panel()
        self.label(f"Phase {self.phase + 1} of 3  ·  {TITLES[self.phase]}", 17, GREEN)
        target = self.targets[self.phase]
        if self.phase == 0:
            digits = tk.Frame(self.body, bg=BG)
            digits.pack(pady=4)
            for index, (bit, weight) in enumerate(zip(f"{target:04b}", WEIGHTS)):
                tk.Label(digits, text=bit, width=3, bg=PANEL, fg=AMBER if bit == "1" else MUTED,
                         font=("TkFixedFont", 22, "bold")).grid(row=0, column=index, padx=4)
                if self.guided:
                    tk.Label(digits, text=str(weight), bg=BG, fg=MUTED).grid(row=1, column=index)
        elif self.phase == 1:
            self.label(str(target), 26, AMBER)
        else:
            self.label(self.wire_prompt(target), 21, AMBER)
        instructions = (
            "Add the place values wherever you see a 1. Enter the total.\n"
            "* erases a digit. # submits. Keyboard: Backspace and Enter.",
            "Lift the covers and set the switches from left to right.\n"
            "Up = 1, down = 0. Press the round button to submit.",
            "Match each plug to its goal. When all five say OK, press the round button.",
        )
        instruction = instructions[self.phase]
        if not self.hardware and self.phase in (1, 2):
            instruction = (
                "Click the four switches to set their positions. Up = 1, down = 0."
                if self.phase == 1 else
                "Click a wire to change it. Match all five goals."
            ) + "\nPress Submit to check your answer."
        if self.guided:
            self.label(instruction, 13)

        if self.practice:
            example = PRACTICE[self.phase] if self.phase != 2 else (
                "Unplug 1 and 5. Leave 2, 3 and 4 plugged in. Then submit."
            )
            self.label(example, 11, AMBER)
            self.action("Practice menu", self.briefing)
        self.answer = self.label("", 16)
        self.feedback = self.label("", 13, RED)
        hint = self.label("", 11, AMBER)
        controls = tk.Frame(self.body, bg=BG)
        controls.pack(pady=2)
        self.diagram = None
        if self.phase == 0:
            for index, key in enumerate("123456789*0#"):
                tk.Button(controls, text=key, width=5, command=lambda k=key: self.key(k)).grid(
                    row=index // 6, column=index % 6, padx=3, pady=2
                )
        else:
            self.diagram = PanelDiagram(controls, self.phase, WIRE_WEIGHTS if self.phase == 2 else WEIGHTS,
                                        None if self.hardware else self.flip,
                                        width=min(484, self.text_width), guided=self.guided)
            self.diagram.pack()
            if not self.hardware:
                tk.Button(controls, text="Submit", command=self.submit).pack(pady=4)
        if self.guided and not self.practice and self.phase != 2:
            tk.Button(self.body, text="Need a hint?", command=lambda: self.menu_action(
                lambda: hint.configure(text=HINTS[self.phase])
            )).pack(pady=4)
        self.refresh_input()
        self.deadline = time.monotonic() + self.remaining
        self.active = True

    def wire_prompt(self, target):
        bits = f"{target:05b}"
        if not self.guided:
            return {"Easy": bits, "Medium": str(target), "Hard": f"{target:X}"}[self.level]
        unplug = ", ".join(str(i) for i, bit in enumerate(bits, 1) if bit == "1")
        return f"Pull plugs {unplug} only"

    def update_submit_light(self):
        if self.hardware:
            lit = self.active and self.phase in (1, 2) and int(time.monotonic() * 4) % 2 == 0
            if self.submit_light != lit:
                self.submit_light = lit
                config.component_button_RGB[1].value = not lit

    def read_panel(self):
        if self.phase == 1:
            self.bits = [int(pin.value) for pin in config.component_toggles]
        elif self.phase == 2:
            self.bits = [int(not pin.value) for pin in config.component_wires]

    def refresh_input(self):
        if self.phase == 0:
            self.answer.configure(text=f"Your answer   {self.entry or '—'}")
            return
        bits = "".join(map(str, self.bits))
        reading = f"Panel reads {bits}"
        if self.guided:
            reading += f"   ·   Decimal value {int(bits, 2)}"
        self.answer.configure(text=reading)
        goal = None
        if self.phase == 2 and self.guided:
            goal = [int(bit) for bit in f"{self.targets[2]:05b}"]
            matches = sum(actual == wanted for actual, wanted in zip(self.bits, goal))
            self.answer.configure(text=f"{matches} of 5 wires match", fg=GREEN if matches == 5 else AMBER)
        self.diagram.draw(self.bits, goal)

    def flip(self, index):
        if self.active and not self.hardware and self.phase in (1, 2):
            self.bits[index] = 1 - self.bits[index]
            self.sounds.play("beep")
            self.refresh_input()

    def key(self, key):
        if not self.active or self.phase != 0:
            return
        if key == "#":
            self.submit()
            return
        if key == "*":
            self.entry = self.entry[:-1]
        elif key in "0123456789" and len(self.entry) < 2:
            self.entry += key
        else:
            return
        self.sounds.play("beep")
        self.refresh_input()

    def keyboard(self, event):
        if self.waiting_for_start and event.char in ("0", "1", "2", "3"):
            self.menu_key(event.char)
            return "break"
        if event.keysym in ("Return", "KP_Enter"):
            if self.active and (self.phase == 0 or not self.hardware):
                self.submit()
        elif event.keysym == "BackSpace":
            self.key("*")
        elif event.char and event.char in "0123456789*#":
            self.key(event.char)

    def submit(self):
        if not self.active:
            return
        self.sounds.play("beep")
        if not self.practice:
            self.remaining = max(0, self.deadline - time.monotonic())
            if self.remaining == 0:
                self.finish(False)
                return
        if self.phase == 0:
            if not self.entry:
                self.feedback.configure(text="Enter an answer first." if self.guided else "No input")
                return
            value = int(self.entry)
        else:
            if self.hardware:
                self.read_panel()
            value = int("".join(map(str, self.bits)), 2)

        self.submissions[self.phase] = value
        if value == self.targets[self.phase]:
            self.completed += 1
            if self.phase == 2:
                self.finish(True)
            else:
                self.phase += 1
                self.show_intro()
        elif self.practice:
            self.wrong_answers += 1
            self.entry = ""
            self.refresh_input()
            self.feedback.configure(text="Try again. Follow the example above.")
        elif self.phase == 2 and self.level == "Hard":
            self.wrong_answers += 1
            self.finish(False, "Incorrect wire combination.")
        else:
            self.wrong_answers += 1
            self.deadline -= 10
            self.entry = ""
            self.refresh_input()
            retry_tip = (
                "Enter the sum of the lit weights.", "Check the live decimal value.",
                "Reconnect any wire that should stay plugged in, then retry."
            )[self.phase]
            self.feedback.configure(text=f"10 seconds lost. {retry_tip}" if self.guided
                                    else "Incorrect · 10 seconds lost")
            self.update_clock()

    def finish(self, won, reason="Time ran out."):
        self.active = False
        if not won:
            self.sounds.play("explosion")
        if won:
            self.show_results(True, reason)
            return
        self.clear()
        self.show_time(math.ceil(self.remaining))
        self.progress.configure(text="MISSION FAILED")
        draw_explosion(self.body, min(480, self.text_width), lambda: self.show_results(False, reason))

    def show_results(self, won, reason):
        self.clear()
        final_seconds = math.ceil(self.remaining)
        self.show_time(final_seconds)
        self.progress.configure(text="PRACTICE RESULTS" if self.practice else "MISSION RESULTS")
        draw_signal(self.body, GREEN if won else RED)
        title = "PRACTICE COMPLETE" if self.practice else "DEFUSED" if won else "GAME OVER"
        self.label(title, 34, GREEN if won else RED)
        self.label("All three puzzles solved." if won else reason, 18)
        self.label(f"Puzzles solved: {self.completed}/3   ·   Wrong submissions: {self.wrong_answers}",
                   13, MUTED)
        if not self.practice:
            minutes, seconds = divmod(final_seconds, 60)
            self.label(f"Time remaining: {minutes:02d}:{seconds:02d}", 13, MUTED)
        self.show_answer_review()
        if self.hardware:
            self.label("Reconnect all five wires before playing again.", 12, AMBER)
        self.retry = self.action("Back to welcome", self.briefing)

    def show_answer_review(self):
        formats = (str, lambda value: f"{value:04b}", lambda value: f"{value:05b}")
        prompts = (f"{self.targets[0]:04b}", str(self.targets[1]), self.wire_prompt(self.targets[2]))
        for index, (module, target, submitted) in enumerate(zip(MODULES, self.targets, self.submissions)):
            format_value = formats[index]
            if submitted is None:
                answer = "No answer submitted"
            else:
                answer = f"You entered {format_value(submitted)}"
            color = GREEN if submitted == target else MUTED
            self.label(f"{module}   {prompts[index]} → {format_value(target)}   ·   {answer}", 12, color)

    def show_time(self, seconds):
        mins, secs = divmod(seconds, 60)
        text = f"{mins:02d}:{secs:02d}"
        self.clock.configure(text="PRACTICE" if self.practice else text,
                             fg=AMBER if self.practice else RED if seconds <= 10 else GREEN)
        self.gauge.configure(value=0 if self.practice else seconds)
        ttk.Style(self.root).configure(
            "Mission.Horizontal.TProgressbar", background=RED if seconds <= 10 else GREEN
        )
        if self.hardware and self.previous_seconds != seconds:
            if self.practice:
                config.component_7seg.fill(0)
            else:
                config.component_7seg.print(text)
        self.previous_seconds = seconds

    def update_clock(self):
        self.remaining = max(0, self.deadline - time.monotonic())
        seconds = math.ceil(self.remaining)
        if self.previous_seconds != seconds:
            self.show_time(seconds)
            if seconds > 0:
                self.sounds.play("tick")
        if seconds == 0:
            self.finish(False)

    def update(self):
        if self.waiting_for_start and self.hardware:
            pressed = self.panel_keys()
            new = pressed - self.menu_keys_down
            self.menu_keys_down = pressed
            if len(new) == 1:
                self.menu_key(new.pop())
        if self.active and not self.practice:
            self.update_clock()
        if self.active and self.hardware:
            if self.phase == 0:
                pressed = set(config.component_keypad.pressed_keys)
                new = pressed - self.keys_down
                self.keys_down = pressed
                if len(new) == 1:
                    self.key(str(new.pop()))
            else:
                before = self.bits
                self.read_panel()
                if before != self.bits:
                    for old, new in zip(before, self.bits):
                        if old != new:
                            self.sounds.play("beep")
                    self.refresh_input()
                pressed = bool(config.component_button_state.value)
                if pressed and not self.button_down:
                    self.submit()
                self.button_down = pressed
        self.update_submit_light()
        self.root.after(50, self.update)

    def close(self):
        if self.hardware:
            config.component_button_RGB[1].value = True
            config.component_7seg.fill(0)
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--desktop", action="store_true", help="play with on-screen controls")
    mode.add_argument("--pi", action="store_true", help="use the Raspberry Pi panel")
    parser.parse_args()
    root = tk.Tk()
    Game(root)
    root.mainloop()


if __name__ == "__main__":
    main()



        
