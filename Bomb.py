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
        
