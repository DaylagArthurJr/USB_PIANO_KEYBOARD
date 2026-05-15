import sys
import os
import platform
import subprocess

# ── 1. ARCHITECTURE LAUNCHER ──────────────────────────────────────
def ensure_32bit():
    if platform.architecture()[0] == '64bit':
        print("Detected 64-bit environment. Searching for 32-bit Python...")
        possible_pythons = [
            r"C:\Users\{}\AppData\Local\Programs\Python\Python311-32\python.exe".format(os.getlogin()),
            r"C:\Python311-32\python.exe",
            "python.exe" 
        ]
        for py_path in possible_pythons:
            try:
                result = subprocess.check_output(
                    [py_path, "-c", "import platform; print(platform.architecture()[0])"], 
                    stderr=subprocess.STDOUT, text=True
                )
                if "32bit" in result:
                    print(f">>> Restarting in 32-bit mode: {py_path}")
                    os.execv(py_path, [py_path] + sys.argv)
            except Exception:
                continue
        print("!! WARNING: 32-bit Python not found. Hardware initialization may fail.")

ensure_32bit()

# ── 2. IMPORTS ────────────────────────────────────────────────────
import ctypes
import time
import pygame
import numpy as np
import threading

# ── 3. PORTABLE DLL LOADING ───────────────────────────────────────
def get_resource_path(relative_path):
    try: base_path = sys._MEIPASS
    except Exception: base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ── 4. CONSTANTS & CONFIG ─────────────────────────────────────────
SCREEN_W, SCREEN_H = 800, 600
FPS = 60

BLACK, WHITE = (0, 0, 0), (255, 255, 255)
DARK_GRAY, GRAY, LIGHT_GRAY = (30, 30, 30), (60, 60, 60), (180, 180, 180)
RED, GREEN, BLUE = (220, 50, 50), (50, 220, 50), (50, 100, 220)
YELLOW, PURPLE, CYAN = (220, 200, 50), (140, 50, 220), (50, 200, 220)
DARK_BLUE, GOLD = (20, 20, 60), (255, 215, 0)

NOTE_COLORS = {
    'C': BLUE, 'D': RED, 'E': YELLOW, 'F': WHITE,
    'G': BLUE, 'A': RED, 'B': YELLOW, 'C5': WHITE,
}

# ── 5. CH341A HARDWARE SETUP ──────────────────────────────────────
DLL_NAME = "CH341DLL.DLL"
dll_path = get_resource_path(DLL_NAME)

try:
    CH341DLL = ctypes.WinDLL(dll_path)
    DEVICE_INDEX = 0
    CH341DLL.CH341OpenDevice.restype  = ctypes.c_ulong
    CH341DLL.CH341CloseDevice.restype = None
    CH341DLL.CH341Set_D5_D0.restype   = ctypes.c_bool
    CH341DLL.CH341GetInput.restype    = ctypes.c_bool
    CH341DLL.CH341OpenDevice(DEVICE_INDEX)

    for _ in range(10):
        status = ctypes.c_ulong(0)
        CH341DLL.CH341GetInput(DEVICE_INDEX, ctypes.byref(status))
        time.sleep(0.01)
except Exception as e:
    print(f"Hardware initialization failed: {e}")

ERR, PEMP, INT, SLCT, WAIT = 0x0100, 0x0200, 0x0400, 0x0800, 0x2000  
DS, SH_CP, ST_CP, D5 = 0x01, 0x02, 0x04, 0x20  

NORMAL, SHIFTED = ['C', 'D', 'E', 'F'], ['G', 'A', 'B', 'C5']
ALL_NOTES = ['C', 'D', 'E', 'F', 'G', 'A', 'B', 'C5']

FREQUENCIES = {
    'C': 261.63, 'D': 293.66, 'E': 329.63, 'F': 349.23,
    'G': 392.00, 'A': 440.00, 'B': 493.88, 'C5': 523.25,
}

NOTE_LED = {
    'C': 0b00000001, 'D': 0b00000010, 'E': 0b00000100, 'F': 0b00001000,
    'G': 0b00010000, 'A': 0b00100000, 'B': 0b01000000, 'C5': 0b10000000,
}

C_MAJOR = ['C','D','E','F','G','A','B','C5']
TWINKLE = ['C','C','G','G','A','A','G','F','F','E','E','D','D','C',
           'G','G','F','F','E','E','D','G','G','F','F','E','E','D',
           'C','C','G','G','A','A','G','F','F','E','E','D','D','C']

# ── 6. AUDIO ENGINE ───────────────────────────────────────────────
pygame.mixer.init(frequency=44100, size=-16, channels=8, buffer=512)

def generate_tone(frequency, duration=0.5, volume=0.5):
    sample_rate = 44100
    samples = int(sample_rate * duration)
    t = np.linspace(0, duration, samples, False)
    wave = np.sin(2 * np.pi * frequency * t) * volume
    wave = (wave * 32767).astype(np.int16)
    stereo = np.column_stack([wave, wave])
    return pygame.sndarray.make_sound(stereo)

def play_note(note):
    sound = generate_tone(FREQUENCIES[note])
    sound.play() 

# ── 7 & 8. HARDWARE OUTPUT MANAGER (THREAD-SAFE) ──────────────────
port_lock = threading.Lock()
DIR_MASK = DS | SH_CP | ST_CP | D5  
out_state = 0x00                    

def buzzer_on():
    global out_state
    with port_lock:
        out_state |= D5
        try: CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
        except: pass

def buzzer_off():
    global out_state
    with port_lock:
        out_state &= ~D5
        try: CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
        except: pass

def buzzer_beep(duration=0.05):
    buzzer_on(); time.sleep(duration); buzzer_off()

def buzzer_correct(): threading.Thread(target=lambda: buzzer_beep(0.1), daemon=True).start()
def buzzer_wrong(): threading.Thread(target=lambda: (buzzer_beep(0.05), time.sleep(0.05), buzzer_beep(0.05)), daemon=True).start()
def buzzer_victory():
    def _v():
        for d in [0.1, 0.1, 0.1, 0.3]: buzzer_beep(d); time.sleep(0.05)
    threading.Thread(target=_v, daemon=True).start()
def buzzer_press(): threading.Thread(target=lambda: buzzer_beep(0.05), daemon=True).start()

def set_leds(byte):
    global out_state
    with port_lock:
        try:
            out_state &= ~(DS | SH_CP | ST_CP)
            CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
            
            for i in range(7, -1, -1):
                bit = (byte >> i) & 1
                data_val = DS if bit else 0
                
                out_state = (out_state & ~DS) | data_val
                CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
                out_state |= SH_CP
                CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
                out_state &= ~SH_CP
                CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
                
            out_state |= ST_CP
            CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
            out_state &= ~ST_CP
            CH341DLL.CH341Set_D5_D0(DEVICE_INDEX, DIR_MASK, out_state)
        except: pass

def led_on(note): set_leds(NOTE_LED[note])
def led_off(): set_leds(0x00)

# ── 9. BUTTON READING (THE USB HICCUP FIX) ────────────────────────
def read_pins():
    try:
        status = ctypes.c_ulong(0)
        # Ask the DLL for the hardware status and check if it succeeded
        success = CH341DLL.CH341GetInput(DEVICE_INDEX, ctypes.byref(status))
        
        # If the USB drops or hiccups, return all False so it doesn't get stuck!
        if not success:
            return [False]*5

        val = status.value
        return [
            not bool(val & ERR),  
            not bool(val & PEMP), 
            not bool(val & INT),  
            not bool(val & SLCT), 
            bool(val & WAIT), # Using your verified logic! 
        ]
    except: 
        return [False]*5

# ── 10. UI HELPERS & STATE ────────────────────────────────────────
def draw_button(screen, rect, text, color, font, text_color=BLACK, hover=False):
    c = tuple(min(255, x + 40) for x in color) if hover else color
    pygame.draw.rect(screen, c, rect, border_radius=12)
    pygame.draw.rect(screen, WHITE, rect, 2, border_radius=12)
    label = font.render(text, True, text_color)
    screen.blit(label, (rect.centerx - label.get_width()//2, rect.centery - label.get_height()//2))

def is_hovered(rect): return rect.collidepoint(pygame.mouse.get_pos())
def is_clicked(rect, event): return (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and rect.collidepoint(event.pos))

class AppState:
    def __init__(self):
        self.mode = 'menu'; self.shift = False; self.active_notes = []
        self.led_notes = []; self.message = ''; self.message2 = ''
        self.game_name = ''; self.game_seq = []; self.game_step = 0
        self.game_done = False; self.prev_shift = False

state = AppState()
stop_game = threading.Event()

# ── 11. GAME THREAD ───────────────────────────────────────────────
def game_runner(sequence, name):
    state.game_step, state.game_done = 0, False
    state.message2, state.shift, state.prev_shift = '', False, False

    for i, note in enumerate(sequence):
        if stop_game.is_set(): return
        state.game_step = i + 1
        state.message = f"Step {i+1}/{len(sequence)} -> Press: {note}"
        state.led_notes = [note]; led_on(note)
        correct = False
        while not correct and not stop_game.is_set():
            bits = read_pins()
            if bits[4] and not state.prev_shift: state.shift = not state.shift
            state.prev_shift = bits[4]
            notes = SHIFTED if state.shift else NORMAL
            for j in range(4):
                if bits[j]:
                    pressed = notes[j]
                    if pressed == note:
                        play_note(note); buzzer_correct()
                        state.message2 = f"Correct! {note}"; correct = True
                    else:
                        buzzer_wrong()
                        state.message2 = f"Wrong! Expected {note} got {pressed}"
            time.sleep(0.05)
        led_off(); state.led_notes = []; time.sleep(0.3)

    if not stop_game.is_set():
        state.game_done = True
        state.message, state.message2 = f"🎉 {name} Complete!", "Playing full sequence..."
        buzzer_victory(); time.sleep(0.5)
        for note in sequence:
            if stop_game.is_set(): return
            led_on(note); play_note(note); buzzer_beep(0.1)
            time.sleep(0.6); led_off(); time.sleep(0.1)
        state.message, state.message2, state.mode = '', '', 'game_menu'

# ── 12. SCREEN DRAWING FUNCTIONS ──────────────────────────────────
BACK_RECT = pygame.Rect(10, 10, 120, 38)
def draw_back(screen, font_small):
    draw_button(screen, BACK_RECT, "BACK", GRAY, font_small, text_color=WHITE, hover=is_hovered(BACK_RECT))

def draw_menu(screen, font_big, font_med, font_small, events):
    screen.fill(DARK_BLUE)
    title = font_big.render("PIANO MIDI KEYBOARD", True, GOLD)
    screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 80))
    sub = font_small.render("CH341A Interface Parallel Keyboard", True, LIGHT_GRAY)
    screen.blit(sub, (SCREEN_W//2 - sub.get_width()//2, 140))
    btns = [("1  PLAY INSTRUMENT", GREEN, 220, 'play'), ("2  TUTORIAL MODE", YELLOW, 310, 'game_menu'), ("3  EXIT", RED, 400, 'exit')]
    for i, (text, color, y, action) in enumerate(btns):
        rect = pygame.Rect(200, y, 400, 60)
        draw_button(screen, rect, text, color, font_med, text_color=BLACK, hover=is_hovered(rect))
        for event in events:
            key_pressed = (event.type == pygame.KEYDOWN and event.key == [pygame.K_1, pygame.K_2, pygame.K_3][i])
            if is_clicked(rect, event) or key_pressed:
                if action == 'exit': return 'exit'
                state.shift, state.prev_shift, state.mode = False, False, action
    hint = font_small.render("Press 1/2/3 or click", True, DARK_GRAY)
    screen.blit(hint, (SCREEN_W//2 - hint.get_width()//2, 490))
    return None

def draw_play(screen, font_big, font_med, font_small, events):
    screen.fill(DARK_GRAY)
    draw_back(screen, font_small)
    for event in events:
        if is_clicked(BACK_RECT, event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            led_off(); buzzer_off()
            state.active_notes, state.led_notes, state.shift, state.prev_shift, state.mode = [], [], False, False, 'menu'
            return
    title = font_med.render("PLAY MODE", True, WHITE)
    screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 30))
    shift_text = font_small.render(f"MODE: {'SHIFTED -> G A B C5' if state.shift else 'NORMAL -> C D E F'}", True, CYAN if state.shift else LIGHT_GRAY)
    screen.blit(shift_text, (SCREEN_W//2 - shift_text.get_width()//2, 75))
    notes = SHIFTED if state.shift else NORMAL
    key_w, key_h, start_x, key_y = 140, 180, (SCREEN_W - (140 * 4 + 30)) // 2, 120
    
    for i, note in enumerate(notes):
        x = start_x + i * (key_w + 10)
        rect = pygame.Rect(x, key_y, key_w, key_h)
        is_active = note in state.active_notes 
        color = NOTE_COLORS[note] if is_active else GRAY
        txt_color = BLACK if (note in ['F','C5'] and is_active) else WHITE
        draw_button(screen, rect, note, color, font_med, text_color=txt_color, hover=is_hovered(rect))
        for event in events:
            if is_clicked(rect, event):
                state.active_notes, state.led_notes = [note], [note]
                led_on(note); play_note(note); buzzer_press()
        num = font_small.render(f"BTN {i+1}", True, LIGHT_GRAY)
        screen.blit(num, (rect.centerx - num.get_width()//2, rect.bottom - 28))
        
    shift_rect = pygame.Rect(SCREEN_W//2 - 80, 320, 160, 50)
    draw_button(screen, shift_rect, "BTN 5 SHIFT", PURPLE if state.shift else GRAY, font_small, text_color=WHITE, hover=is_hovered(shift_rect))
    for event in events:
        if is_clicked(shift_rect, event): state.shift = not state.shift
        
    if state.active_notes:
        notes_str = " + ".join(state.active_notes)
        prefix = "CHORD: " if len(state.active_notes) > 1 else "NOTE: "
        note_text = font_big.render(f"{prefix}{notes_str}", True, WHITE)
        screen.blit(note_text, (SCREEN_W//2 - note_text.get_width()//2, 390))
        
    led_y, led_x_start = 470, SCREEN_W//2 - (8 * 45)//2
    for i, note in enumerate(ALL_NOTES):
        cx = led_x_start + i * 45 + 15
        color = NOTE_COLORS[note] if note in state.led_notes else DARK_GRAY 
        pygame.draw.circle(screen, color, (cx, led_y + 15), 15)
        pygame.draw.circle(screen, WHITE,  (cx, led_y + 15), 15, 1)
        ln = font_small.render(note, True, LIGHT_GRAY)
        screen.blit(ln, (cx - ln.get_width()//2, led_y + 35))

def draw_game_menu(screen, font_big, font_med, font_small, events):
    screen.fill(DARK_BLUE)
    draw_back(screen, font_small)
    for event in events:
        if is_clicked(BACK_RECT, event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            state.mode = 'menu'
            return
    title = font_big.render("TUTORIAL MODE", True, GOLD)
    screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 80))
    btns = [("1  C MAJOR SCALE", GREEN, 220, C_MAJOR, "C Major Scale"), ("2  TWINKLE STAR", YELLOW, 310, TWINKLE, "Twinkle Star"), ("3  BACK TO MENU", RED, 400, None, None)]
    for i, (text, color, y, seq, name) in enumerate(btns):
        rect = pygame.Rect(200, y, 400, 60)
        draw_button(screen, rect, text, color, font_med, text_color=BLACK, hover=is_hovered(rect))
        for event in events:
            key_pressed = (event.type == pygame.KEYDOWN and event.key == [pygame.K_1, pygame.K_2, pygame.K_3][i])
            if is_clicked(rect, event) or key_pressed:
                if seq is None: state.mode = 'menu'
                else:
                    stop_game.clear()
                    state.game_name, state.game_seq, state.shift, state.prev_shift, state.mode = name, seq, False, False, 'game'
                    threading.Thread(target=game_runner, args=(seq, name), daemon=True).start()

def draw_game(screen, font_big, font_med, font_small, events):
    screen.fill(DARK_GRAY)
    draw_back(screen, font_small)
    for event in events:
        if is_clicked(BACK_RECT, event) or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
            stop_game.set(); led_off(); buzzer_off()
            state.led_notes, state.message, state.message2, state.shift, state.prev_shift, state.mode = [], '', '', False, False, 'game_menu'
            return
    title = font_med.render(f"TUTORIAL: {state.game_name}", True, GOLD)
    screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 30))
    if state.game_seq:
        prog = font_small.render(f"Progress: {state.game_step}/{len(state.game_seq)}", True, LIGHT_GRAY)
        screen.blit(prog, (SCREEN_W//2 - prog.get_width()//2, 80))
        bar_w, bar_x = 600, (SCREEN_W - 600) // 2
        pygame.draw.rect(screen, DARK_GRAY, (bar_x, 108, bar_w, 20), border_radius=10)
        fill = int(bar_w * state.game_step / len(state.game_seq))
        pygame.draw.rect(screen, GREEN, (bar_x, 108, fill,  20), border_radius=10)
    if state.message:
        msg = font_med.render(state.message, True, WHITE)
        screen.blit(msg, (SCREEN_W//2 - msg.get_width()//2, 155))
    if state.message2:
        c = (GREEN if 'Correct' in state.message2 else RED if 'Wrong' in state.message2 else CYAN)
        msg2 = font_med.render(state.message2, True, c)
        screen.blit(msg2, (SCREEN_W//2 - msg2.get_width()//2, 210))
    led_y, led_x_start = 270, SCREEN_W//2 - (8 * 60)//2
    for i, note in enumerate(ALL_NOTES):
        cx = led_x_start + i * 60 + 20
        is_active = note in state.led_notes 
        color = NOTE_COLORS[note] if is_active else DARK_GRAY
        radius = 22 if is_active else 18
        pygame.draw.circle(screen, color, (cx, led_y + 20), radius)
        pygame.draw.circle(screen, WHITE,  (cx, led_y + 20), radius, 2)
        ln = font_small.render(note, True, WHITE if is_active else LIGHT_GRAY)
        screen.blit(ln, (cx - ln.get_width()//2, led_y + 48))
    notes = SHIFTED if state.shift else NORMAL
    key_w, key_h, start_x, key_y = 100, 110, (SCREEN_W - (100 * 4 + 30)) // 2, 360
    for i, note in enumerate(notes):
        x = start_x + i * (key_w + 10)
        rect = pygame.Rect(x, key_y, key_w, key_h)
        is_target = note in state.led_notes 
        color = NOTE_COLORS[note] if is_target else GRAY
        txt_color = BLACK if (is_target and note in ['F','C5']) else WHITE
        draw_button(screen, rect, note, color, font_med, text_color=txt_color, hover=is_hovered(rect))
    shift_text = font_small.render(f"SHIFT: {'ON -> G A B C5' if state.shift else 'OFF -> C D E F'}", True, CYAN if state.shift else LIGHT_GRAY)
    screen.blit(shift_text, (SCREEN_W//2 - shift_text.get_width()//2, 490))
    hint = font_small.render("ESC / BACK = Stop Tutorial", True, GRAY)
    screen.blit(hint, (SCREEN_W//2 - hint.get_width()//2, SCREEN_H - 25))

# ── 13. MAIN LOOP ─────────────────────────────────────────────────
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("CH341A Piano MIDI Keyboard")
    clock = pygame.time.Clock()
    font_big = pygame.font.SysFont("Arial", 42, bold=True)
    font_med = pygame.font.SysFont("Arial", 28, bold=True)
    font_small = pygame.font.SysFont("Arial", 18)
    state.shift, state.prev_shift, prev_notes, prev_shift, running = False, False, [], False, True

    while running:
        clock.tick(FPS)
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT: running = False

        if state.mode == 'play':
            bits = read_pins()
            if bits[4] and not prev_shift: state.shift = not state.shift
            prev_shift = bits[4]
            notes = SHIFTED if state.shift else NORMAL
            
            # Get all currently pressed notes
            pressed = [notes[i] for i in range(4) if bits[i]]
            
            # If the combination of pressed buttons has changed
            if pressed != prev_notes:
                state.active_notes = pressed
                state.led_notes = pressed

                if pressed:
                    combined_byte = 0
                    for n in pressed:
                        combined_byte |= NOTE_LED[n]
                    set_leds(combined_byte)

                    new_notes = [n for n in pressed if n not in prev_notes]
                    if new_notes:
                        for n in new_notes:
                            play_note(n) 
                        buzzer_press()
                else:
                    led_off()
                    
                prev_notes = pressed

        if state.mode == 'menu':
            if draw_menu(screen, font_big, font_med, font_small, events) == 'exit': running = False
        elif state.mode == 'play': draw_play(screen, font_big, font_med, font_small, events)
        elif state.mode == 'game_menu': draw_game_menu(screen, font_big, font_med, font_small, events)
        elif state.mode == 'game': draw_game(screen, font_big, font_med, font_small, events)

        pygame.display.flip()

    stop_game.set()
    led_off(); buzzer_off()
    try: CH341DLL.CH341CloseDevice(DEVICE_INDEX)
    except: pass
    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()