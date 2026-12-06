""
Cool Piano  -  a playable piano with falling-note songs and sparkles.

Install once (in the VS Code terminal):
    python -m pip install pygame numpy

Run:
    python piano.py

Controls
    Keyboard keys (like a real piano):
        white keys :  A  S  D  F  G  H  J  K  L  ;
        black keys :    W  E     T  Y  U     O  P
    Z / X     = move down / up one octave
    SPACE     = hold for sustain (notes ring on)
    1 2 3     = auto-play a song (Twinkle, Ode to Joy, Fur Elise)
    0         = stop the song
    Mouse     = click the piano keys
    ESC       = quit
"""
import colorsys
import random
import sys
import time

import numpy as np
import pygame

# ------------------------------------------------------------------ setup
SR = 44100                                  # audio sample rate
pygame.mixer.pre_init(SR, -16, 1, 512)      # mono, 16-bit, small buffer = low delay
pygame.init()
pygame.mixer.set_num_channels(48)

W, H = 1200, 720
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("Cool Piano")
clock = pygame.time.Clock()

FONT_BIG = pygame.font.SysFont("segoeui", 40, bold=True)
FONT = pygame.font.SysFont("segoeui", 20)
FONT_SMALL = pygame.font.SysFont("segoeui", 16)

LOW, HIGH = 48, 83                          # C3 .. B5  (MIDI note numbers)
BLACK = {1, 3, 6, 8, 10}                    # semitone positions that are black keys
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def note(name):
    """'C4' -> 60, 'D#5' -> 75 (MIDI number)."""
    pitch = name[:-1]
    octave = int(name[-1])
    return NAMES.index(pitch) + 12 * (octave + 1)


# ------------------------------------------------------- sound synthesis
def make_sound(midi):
    """Build a piano-like tone: several harmonics that fade at different speeds."""
    freq = 440.0 * 2 ** ((midi - 69) / 12)
    dur = 3.0
    t = np.linspace(0, dur, int(SR * dur), endpoint=False)
    wave = np.zeros_like(t)
    for h, amp in enumerate([1.0, 0.55, 0.30, 0.18, 0.10, 0.06], start=1):
        decay = 1.1 + 0.9 * h               # higher harmonics die faster
        wave += amp * np.sin(2 * np.pi * freq * h * t) * np.exp(-decay * t)
    wave += 0.25 * np.sin(2 * np.pi * freq * 1.004 * t) * np.exp(-1.3 * t)  # slight "chorus"
    wave *= np.minimum(1.0, t / 0.004)      # 4 ms attack so there is no click
    wave /= np.max(np.abs(wave))
    samples = (wave * 0.5 * 32767).astype(np.int16)
    if pygame.mixer.get_init()[2] == 2:     # your PC opened the mixer in stereo,
        samples = np.column_stack((samples, samples))   # so send the same sound to both speakers
    return pygame.sndarray.make_sound(samples)


print("Building piano sounds...")
SOUNDS = {m: make_sound(m) for m in range(LOW, HIGH + 1)}

# ---------------------------------------------------------- piano layout
WHITE_COUNT = sum(1 for m in range(LOW, HIGH + 1) if m % 12 not in BLACK)
WW = W / WHITE_COUNT                        # white key width
BW = WW * 0.6                               # black key width
KEY_TOP = H - 250
WH_H, BL_H = 250, 150

KEYS = {}                                   # midi -> pygame.Rect
wi = 0
for m in range(LOW, HIGH + 1):
    if m % 12 in BLACK:
        KEYS[m] = pygame.Rect(int(wi * WW - BW / 2), KEY_TOP, int(BW), BL_H)
    else:
        KEYS[m] = pygame.Rect(int(wi * WW), KEY_TOP, int(WW) - 1, WH_H)
        wi += 1
DRAW_ORDER = sorted(KEYS, key=lambda m: m % 12 in BLACK)   # white first, black on top


def key_at(pos):
    for m in sorted(KEYS, key=lambda m: m % 12 not in BLACK):  # black keys tested first
        if KEYS[m].collidepoint(pos):
            return m
    return None


def colour(m, s=0.75, v=1.0):
    """Rainbow colour from pitch."""
    r, g, b = colorsys.hsv_to_rgb(((m - LOW) / (HIGH - LOW)) * 0.85, s, v)
    return int(r * 255), int(g * 255), int(b * 255)


# ----------------------------------------------------------------- songs
def song(tempo, notes):
    return tempo, notes


R = None   # a rest
TWINKLE = song(100, [
    ("C4", 1), ("C4", 1), ("G4", 1), ("G4", 1), ("A4", 1), ("A4", 1), ("G4", 2),
    ("F4", 1), ("F4", 1), ("E4", 1), ("E4", 1), ("D4", 1), ("D4", 1), ("C4", 2),
    ("G4", 1), ("G4", 1), ("F4", 1), ("F4", 1), ("E4", 1), ("E4", 1), ("D4", 2),
    ("G4", 1), ("G4", 1), ("F4", 1), ("F4", 1), ("E4", 1), ("E4", 1), ("D4", 2),
    ("C4", 1), ("C4", 1), ("G4", 1), ("G4", 1), ("A4", 1), ("A4", 1), ("G4", 2),
    ("F4", 1), ("F4", 1), ("E4", 1), ("E4", 1), ("D4", 1), ("D4", 1), ("C4", 2),
])
ODE = song(112, [
    ("E4", 1), ("E4", 1), ("F4", 1), ("G4", 1), ("G4", 1), ("F4", 1), ("E4", 1), ("D4", 1),
    ("C4", 1), ("C4", 1), ("D4", 1), ("E4", 1), ("E4", 1.5), ("D4", .5), ("D4", 2),
    ("E4", 1), ("E4", 1), ("F4", 1), ("G4", 1), ("G4", 1), ("F4", 1), ("E4", 1), ("D4", 1),
    ("C4", 1), ("C4", 1), ("D4", 1), ("E4", 1), ("D4", 1.5), ("C4", .5), ("C4", 2),
])
ELISE = song(140, [
    ("E5", .5), ("D#5", .5), ("E5", .5), ("D#5", .5), ("E5", .5), ("B4", .5), ("D5", .5), ("C5", .5),
    ("A4", 1.5), (R, .5), ("C4", .5), ("E4", .5), ("A4", .5), ("B4", 1.5), (R, .5),
    ("E4", .5), ("G#4", .5), ("B4", .5), ("C5", 1.5), (R, .5),
    ("E4", .5), ("E5", .5), ("D#5", .5), ("E5", .5), ("D#5", .5), ("E5", .5), ("B4", .5), ("D5", .5), ("C5", .5),
    ("A4", 1.5), (R, .5), ("C4", .5), ("E4", .5), ("A4", .5), ("B4", 1.5), (R, .5),
    ("E4", .5), ("C5", .5), ("B4", .5), ("A4", 3),
])
SONGS = {pygame.K_1: ("Twinkle Twinkle", TWINKLE),
         pygame.K_2: ("Ode to Joy", ODE),
         pygame.K_3: ("Fur Elise", ELISE)}

# --------------------------------------------------------------- state
KEYMAP = {pygame.K_a: 0, pygame.K_w: 1, pygame.K_s: 2, pygame.K_e: 3, pygame.K_d: 4,
          pygame.K_f: 5, pygame.K_t: 6, pygame.K_g: 7, pygame.K_y: 8, pygame.K_h: 9,
          pygame.K_u: 10, pygame.K_j: 11, pygame.K_k: 12, pygame.K_o: 13, pygame.K_l: 14,
          pygame.K_p: 15, pygame.K_SEMICOLON: 16}

octave_shift = 0
sustain = False
channels = {}          # midi -> channel that is playing it
held = {}              # computer key / "mouse" -> midi being held
glow = {}              # midi -> brightness 0..1 (fades after release)
down = set()           # midi notes currently held down
sustained = set()      # released while sustain pedal was down
particles = []
events = []            # scheduled notes of the current song
song_name = ""
song_start = 0.0
SPEED = 230            # falling-note speed in pixels per second
LEAD_IN = 2.5          # seconds before the first note


def press(m):
    ch = SOUNDS[m].play()
    if ch:
        channels[m] = ch
    down.add(m)
    glow[m] = 1.0
    r = KEYS[m]
    for _ in range(14):
        particles.append([r.centerx + random.uniform(-8, 8), KEY_TOP,
                          random.uniform(-70, 70), random.uniform(-260, -90),
                          random.uniform(0.6, 1.2), colour(m)])


def release(m):
    down.discard(m)
    if sustain:
        sustained.add(m)
    elif m in channels:
        channels[m].fadeout(350)


def start_song(name, data):
    global events, song_name, song_start
    stop_song()
    tempo, notes = data
    beat = 60.0 / tempo
    t = 0.0
    events = []
    for n, b in notes:
        if n is not None:
            events.append({"m": note(n), "start": t * beat, "dur": b * beat, "on": False, "off": False})
        t += b
    song_name = name
    song_start = time.time() + LEAD_IN


def stop_song():
    global events, song_name
    for e in events:
        if e["on"] and not e["off"]:
            release(e["m"])
    events = []
    song_name = ""


# --------------------------------------------------------- background
BG = pygame.Surface((W, H))
for y in range(H):
    k = y / H
    pygame.draw.line(BG, (int(12 + 25 * k), int(10 + 15 * k), int(35 + 50 * k)), (0, y), (W, y))
STARS = [(random.randint(0, W), random.randint(0, KEY_TOP - 20), random.randint(1, 2)) for _ in range(90)]


def draw_round_rect(surf, rect, col, radius=6):
    pygame.draw.rect(surf, col, rect, border_radius=radius)


def main():
    global octave_shift, sustain
    selftest = "--selftest" in sys.argv
    frames = 0
    if selftest:
        start_song(*SONGS[pygame.K_1])

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        now = time.time()
        frames += 1
        if selftest and frames > 90:
            running = False

        # ---------------------------------------------------- input
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key == pygame.K_ESCAPE:
                    running = False
                elif ev.key == pygame.K_z:
                    octave_shift = max(-1, octave_shift - 1)
                elif ev.key == pygame.K_x:
                    octave_shift = min(1, octave_shift + 1)
                elif ev.key == pygame.K_SPACE:
                    sustain = True
                elif ev.key == pygame.K_0:
                    stop_song()
                elif ev.key in SONGS:
                    start_song(*SONGS[ev.key])
                elif ev.key in KEYMAP and ev.key not in held:
                    m = 60 + 12 * octave_shift + KEYMAP[ev.key]
                    if LOW <= m <= HIGH:
                        held[ev.key] = m
                        press(m)
            elif ev.type == pygame.KEYUP:
                if ev.key == pygame.K_SPACE:
                    sustain = False
                    for m in list(sustained):
                        if m not in down and m in channels:
                            channels[m].fadeout(350)
                    sustained.clear()
                elif ev.key in held:
                    release(held.pop(ev.key))
            elif ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                m = key_at(ev.pos)
                if m is not None:
                    held["mouse"] = m
                    press(m)
            elif ev.type == pygame.MOUSEBUTTONUP and ev.button == 1:
                if "mouse" in held:
                    release(held.pop("mouse"))

        # ---------------------------------------------- song player
        if events:
            t = now - song_start
            for e in events:
                if not e["on"] and t >= e["start"]:
                    press(e["m"])
                    e["on"] = True
                if e["on"] and not e["off"] and t >= e["start"] + e["dur"] * 0.9:
                    release(e["m"])
                    e["off"] = True
            if all(e["off"] for e in events):
                events.clear()

        # ------------------------------------------------------ draw
        screen.blit(BG, (0, 0))
        for x, y, r in STARS:
            c = 120 + int(100 * abs(np.sin(now + x)))
            pygame.draw.circle(screen, (c, c, c), (x, y), r)

        # falling notes
        if events:
            t = now - song_start
            for e in events:
                bottom = min(KEY_TOP - (e["start"] - t) * SPEED, KEY_TOP)
                top = KEY_TOP - (e["start"] + e["dur"] - t) * SPEED
                if e["off"] or bottom < 0 or bottom - top < 2:
                    continue
                r = KEYS[e["m"]]
                bar = pygame.Rect(r.x + 3, int(top), r.w - 6, int(bottom - top))
                draw_round_rect(screen, bar, colour(e["m"]), 8)
                pygame.draw.rect(screen, (255, 255, 255), bar, 2, border_radius=8)

        # keys
        for m in DRAW_ORDER:
            r = KEYS[m]
            g = glow.get(m, 0.0)
            is_black = m % 12 in BLACK
            base = (25, 25, 30) if is_black else (245, 245, 250)
            col = tuple(int(base[i] * (1 - g) + colour(m)[i] * g) for i in range(3))
            if m in down or m in sustained:
                col = colour(m, 0.9, 1.0)
            draw_round_rect(screen, r, col, 5)
            pygame.draw.rect(screen, (60, 60, 70), r, 1, border_radius=5)
            if not is_black and m % 12 == 0:
                lab = FONT_SMALL.render(f"C{m // 12 - 1}", True, (90, 90, 110))
                screen.blit(lab, (r.x + 6, r.bottom - 24))
            glow[m] = max(0.0, g - dt * 2.2)

        # highlight the octave the keyboard controls
        base = 60 + 12 * octave_shift
        lo, hi = max(LOW, base), min(HIGH, base + 16)
        x1, x2 = KEYS[lo].x, KEYS[hi].right
        pygame.draw.rect(screen, (255, 200, 60), (x1, KEY_TOP - 8, x2 - x1, 5), border_radius=3)

        # sparkles
        for p in particles[:]:
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[3] += 500 * dt
            p[4] -= dt
            if p[4] <= 0:
                particles.remove(p)
            else:
                pygame.draw.circle(screen, p[5], (int(p[0]), int(p[1])), max(1, int(4 * p[4])))

        # text
        screen.blit(FONT_BIG.render("Cool Piano", True, (255, 255, 255)), (24, 16))
        info = "A S D F G H J K L ;  white keys   |   W E T Y U O P  black keys"
        screen.blit(FONT.render(info, True, (190, 200, 230)), (24, 66))
        info2 = "Z / X octave   |   SPACE sustain   |   1 2 3 songs   |   0 stop   |   mouse works too"
        screen.blit(FONT.render(info2, True, (190, 200, 230)), (24, 92))
        status = f"Octave shift: {octave_shift:+d}    Sustain: {'ON' if sustain else 'off'}"
        screen.blit(FONT.render(status, True, (255, 200, 60)), (24, 124))
        if events:
            wait = song_start - now
            txt = f"Now playing: {song_name}" if wait <= 0 else f"{song_name} starts in {wait:.1f}s"
            screen.blit(FONT.render(txt, True, (120, 255, 190)), (24, 152))

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()
