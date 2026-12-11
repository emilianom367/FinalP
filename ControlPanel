"""Draw the game panel with Tk so the launcher needs no image assets."""

from math import cos, sin, tau
import tkinter as tk

BACKGROUND = "#101820"
SURFACE = "#192937"
EDGE = "#365166"
TEXT = "#f0f5fa"
MUTED = "#b7cadb"
GREEN = "#7cf6be"
AMBER = "#ffcc72"
CABLE_COLORS = ("#68caf5", "#ffcc72", "#d8aaff", "#7cf6be", "#f197b2")


def draw_signal(parent, color):
    canvas = tk.Canvas(parent, width=320, height=36, bg=BACKGROUND, highlightthickness=0)
    canvas.pack(pady=4)
    canvas.create_line(10, 18, 310, 18, fill=EDGE, width=2)
    for x in (15, 305):
        canvas.create_oval(x - 4, 14, x + 4, 22, fill=color, outline="")
    canvas.create_line(75, 18, 132, 18, 142, 11, 152, 27, 163, 4, 175, 30,
                       186, 18, 245, 18, fill=color, width=2)
    return canvas


def draw_explosion(parent, width, on_done):
    height = 180
    canvas = tk.Canvas(parent, width=width, height=height, bg="#330e09", highlightthickness=0)
    canvas.pack(pady=4)
    x, y = width / 2, 76

    def frame(step):
        canvas.delete("all")
        radius = 10 + step * 4
        for scale, color in ((1.2, "#9e2915"), (0.83, "#f17225"), (0.46, "#ffcc72")):
            r = radius * scale
            canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline="")
        for index in range(12):
            angle = index * tau / 12
            distance = radius * (1.26 + (index % 3) / 7)
            dx, dy = cos(angle) * distance, sin(angle) * distance
            canvas.create_line(x+dx*0.78, y+dy*0.78, x+dx, y+dy, fill="#ffcc72", width=3)
        canvas.create_text(x, 147, text="EXPLOSION", fill="#fff1de",
                           font=("TkDefaultFont", 18, "bold"))
        if step < 17:
            canvas.after(65, frame, step + 1)
        else:
            canvas.after(350, on_done)

    frame(0)


class PanelDiagram(tk.Canvas):
    def __init__(self, parent, phase, weights, on_change, width=484, guided=True):
        super().__init__(parent, width=width, height=112, bg=BACKGROUND, highlightthickness=0)
        self.panel_width = width
        self.phase = phase
        self.guided = guided
        self.weights = weights
        self.on_change = on_change

    def draw(self, bits, goal=None):
        self.delete("all")
        for index, (bit, weight) in enumerate(zip(bits, self.weights)):
            cell = 480 / len(self.weights)
            x = 2 + cell * (index + 0.5)
            half = cell / 2 - 5
            tag = f"position{index}"
            self.create_rectangle(x - half, 3, x + half, 109, fill=SURFACE, outline=EDGE, tags=tag)
            if goal is not None:
                wanted = goal[index]
                border = GREEN if wanted == bit else AMBER
                self.itemconfigure(tag, outline=border)
                self.text(x, 16, f"PLUG {index + 1}", TEXT, tag)
                self.text(x, 31, "Goal: Out" if wanted else "Goal: In", MUTED, tag)
                state = "Out" if bit else "In"
                mark = "OK" if wanted == bit else "Fix"
                self.text(x, 58, f"Now: {state}", TEXT, tag)
                self.text(x, 85, mark, border, tag)
                if self.on_change is not None:
                    self.tag_bind(tag, "<Button-1>", lambda event, i=index: self.on_change(i))
                continue
            self.text(x, 18, f"{index + 1} / {weight}" if self.guided else str(index + 1), MUTED, tag)
            if self.phase == 1:
                state = self.switch(x, bit, tag)
            else:
                self.wire(x, bit, CABLE_COLORS[index], tag)
                state = "OUT" if bit else "IN"
            self.text(x, 95, f"{state} · {bit}", AMBER if bit else TEXT, tag)
            if self.on_change is not None:
                self.tag_bind(tag, "<Button-1>", lambda event, i=index: self.on_change(i))

        self.scale("all", 0, 0, self.panel_width / 484, 1)

    def text(self, x, y, value, color, tag):
        self.create_text(x, y, text=value, fill=color, font=("TkDefaultFont", 9, "bold"), tags=tag)

    def switch(self, x, bit, tag):
        self.create_rectangle(x - 14, 31, x + 14, 78, outline=EDGE, width=2, tags=tag)
        handle_y = 40 if bit else 69
        color = GREEN if bit else MUTED
        self.create_line(x, 54, x, handle_y, fill=color, width=5, tags=tag)
        self.create_oval(x - 7, handle_y - 7, x + 7, handle_y + 7, fill=color, outline="", tags=tag)
        return "UP" if bit else "DOWN"

    def wire(self, x, bit, color, tag):
        end = x + 8 if bit else x + 30
        self.create_oval(x + 25, 60, x + 35, 70, outline=MUTED, width=2, tags=tag)
        self.create_line(x - 32, 65, x - 32, 36, end, 36, end, 65,
                         fill=color, width=4, joinstyle="round", tags=tag)
        return "UNPLUGGED" if bit else "PLUGGED"

