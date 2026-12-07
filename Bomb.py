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
