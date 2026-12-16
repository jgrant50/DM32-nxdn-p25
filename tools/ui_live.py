#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 Jeff Gustafson
"""The radio's UI in a window, to try by hand: the UI simulator of the firmware tree (build/current/tests/host,
uiSimAll --live). Build the tree first with python3 tools/build_current.py (the image step may fail without a
cross compiler: the simulator only needs the patched tree).

  python3 tools/ui_live.py                 the DM-32UV's screen
  python3 tools/ui_live.py --self-test     no window: the simulator and a few keys

Nothing here is the radio: the simulator's radio is a stand-in that answers as the tests need. The screens and the
keys are the firmware's own.

Keys: Up/Down, Enter (OK), Esc or Backspace (Back), 0-9, q Quick menu, m menu key, s side key 2, t Talk to,
space PTT for a second, Page Up / Page Down the channel knob. Shift with a key, or a right click on a button,
is a long press.
"""
import argparse
import os
import subprocess
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREE = os.path.join(REPO, "build", "current")
HOST = os.path.join(TREE, "tests", "host")
GEOM = "240x320i10x5"   # the DM-32UV's screen behind its bezel

# Turned on before every setup: the radio offers P25, NXDN and D-STAR (the simulator's other modes are always built)
PREFIX = "p25 nxdn dstar"
# What a setup button sends after "reset": the channel on view put in a mode
SETUPS = [
    ("DMR", "dlmode:dmr"),
    ("FM", "dlmode:fm"),
    ("P25", "dlmode:p25"),
    ("NXDN", "dlmode:nxdn"),
    ("Fusion (YSF)", "dlmode:ysf"),
    ("D-STAR", "dlmode:dstar"),
    ("M17", "dlmode:m17"),
    ("DMR Tier III (trunked)", "t3 ok"),
    ("Air band AM", "am"),
    ("Broadcast FM", "bcast"),
]
EVENTS = [
    ("DMR call in", "call:3120123,3100,g"),
    ("P25 call in", "p25rx:1234567,100"),
    ("NXDN call in", "nxdnrx:1,100"),
    ("Fusion call in", "ysfrx:N0CALL"),
    ("D-STAR message in", "dstarmessage:Hello_from_N0CALL"),
    ("M17 call in", "m17rx:N0CALL,ALL,0"),
    ("FM signal", "fmrx"),
    ("Call ends", "rxend p25rxend nxdnrxend ysfrxend dstarrxend m17rxend fmrxend"),
    ("GPS on", "gps:on"),
    ("GPS off", "gps:off"),
]
PAD = [["quick", "up", "ctx"], ["back", "ok", "sk2"], ["mon", "down", "tt"],
       ["1", "2", "3"], ["4", "5", "6"], ["7", "8", "9"], ["enc-", "0", "enc+"], ["ptt"]]
LABEL = {"quick": "Quick", "ctx": "Menu", "ok": "OK", "back": "Back", "sk2": "Side 2", "tt": "Talk to",
         "ptt": "PTT", "enc-": "Knob -", "enc+": "Knob +", "mon": "Monitor", "up": "▲", "down": "▼"}
KEYSYM = {"Up": "up", "Down": "down", "Return": "ok", "KP_Enter": "ok",
          "Escape": "back", "BackSpace": "back", "q": "quick", "m": "ctx", "s": "sk2", "t": "tt",
          "space": "ptt", "Prior": "enc-", "Next": "enc+"}
NO_LONG = ("ptt", "enc-", "enc+")


class Sim:
    """uiSimAll --live: a line of script in, the picture file rewritten, a line of answer out"""

    def __init__(self, png, scale):
        exe = os.path.join(HOST, "uiSimAll")
        if not os.path.isdir(HOST):
            sys.exit("no firmware tree: run python3 tools/build_current.py first")
        made = subprocess.run(["make", "-C", HOST, "uiSimAll"], capture_output=True, text=True)
        if made.returncode != 0:
            sys.exit("can't build the simulator:\n" + made.stdout[-2000:] + made.stderr[-2000:])
        cmd = [exe, "--geom", GEOM, "--scale", str(scale), "--out", png, "--live"]
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.png = png
        self._ready()

    def _ready(self):
        if self.p.stdout.readline().strip() != "ready":
            sys.exit("the simulator stopped")

    def send(self, line):
        """"" when the script ran, or why it did not"""
        if not line:
            return ""
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        answer = self.p.stdout.readline().strip()
        self._ready()
        return "" if answer == "ok" else answer

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=5)


def window(sim):
    import tkinter as tk

    root = tk.Tk()
    root.title("DM-32UV UI simulator")
    status = tk.StringVar(value="")
    left = tk.Frame(root)
    left.pack(side="left", padx=8, pady=8)
    screen = tk.Label(left, bd=0)
    screen.pack()
    tk.Label(left, textvariable=status, anchor="w", wraplength=480, justify="left").pack(fill="x")
    right = tk.Frame(root)
    right.pack(side="left", padx=8, pady=8, anchor="n")
    image = [None]

    def show():
        image[0] = tk.PhotoImage(file=sim.png)
        screen.configure(image=image[0])

    def run(line, note=None):
        err = sim.send(line)
        if err:
            status.set(err)
        elif note is not None:
            status.set(note)
        show()

    def key(name, long=False):
        run("long:" + name if long and name not in NO_LONG else name, "")

    pad = tk.LabelFrame(right, text="Keys (right click: long press)")
    pad.pack(fill="x")
    for r, names in enumerate(PAD):
        for c, name in enumerate(names):
            b = tk.Button(pad, text=LABEL.get(name, name), width=7, command=lambda n=name: key(n))
            b.bind("<Button-3>", lambda _e, n=name: key(n, True))
            b.grid(row=r, column=c, padx=1, pady=1)
    setup = tk.LabelFrame(right, text="Channel (starts over)")
    setup.pack(fill="x", pady=(8, 0))
    for i, (text, script) in enumerate(SETUPS):
        tk.Button(setup, text=text, anchor="w",
                  command=lambda s=script, t=text: (sim.send("reset"), run(PREFIX + " " + s, t))
                  ).grid(row=i // 2, column=i % 2, sticky="ew", padx=1, pady=1)
    events = tk.LabelFrame(right, text="Things that happen")
    events.pack(fill="x", pady=(8, 0))
    for i, (text, script) in enumerate(EVENTS):
        tk.Button(events, text=text, anchor="w", command=lambda s=script, t=text: run(s, t)
                  ).grid(row=i // 2, column=i % 2, sticky="ew", padx=1, pady=1)

    def on_key(e):
        name = e.keysym if e.keysym.isdigit() and len(e.keysym) == 1 else KEYSYM.get(e.keysym) or KEYSYM.get(e.keysym.lower())
        if e.keysym.startswith("KP_") and e.keysym[3:].isdigit():
            name = e.keysym[3:]
        if name is not None:
            key(name, bool(e.state & 0x1))

    def tick():
        run("wait:100")     # the radio's clock: messages time out, a command call ends
        root.after(100, tick)

    root.bind("<Key>", on_key)
    run(PREFIX + " " + SETUPS[0][1], SETUPS[0][0])
    root.after(100, tick)
    root.mainloop()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scale", type=int, default=2, help="screen pixels a radio pixel (default 2)")
    ap.add_argument("--self-test", action="store_true", help="no window: check the simulator")
    a = ap.parse_args(argv)
    with tempfile.TemporaryDirectory(prefix="ui_live.") as tmp:
        sim = Sim(os.path.join(tmp, "screen.png"), a.scale)
        try:
            if a.self_test:
                fails = 0
                for text, script in SETUPS + EVENTS:
                    sim.send("reset")
                    err = sim.send(PREFIX + " " + script)
                    print("%-24s %s" % (text, err or "ok"))
                    fails += bool(err)
                return 1 if fails else 0
            window(sim)
        finally:
            sim.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
