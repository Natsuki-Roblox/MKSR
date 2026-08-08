# MIDI Keyboard Support for Roblox
# This was made by Natsuki with love <3
# DISCLAIMER:
# This is a fully open-source project, you can view everything without restrictions or grab code for your own fun ideas :3
# and even use it for learning! <3
# Don't forget to mention me in your projects tho if you're using this :P

import os
os.environ['MIDO_BACKEND'] = 'mido.backends.rtmidi'

import tkinter as tk
from tkinter import ttk, filedialog, simpledialog
import threading
import time
import mido
import keyboard

# MIDI note map structure: note: (pc_key, shift_needed, ctrl_needed)

BASE_61_MAP = {
    36: ('1', False, False), 37: ('1', True, False),
    38: ('2', False, False), 39: ('2', True, False),
    40: ('3', False, False),
    41: ('4', False, False), 42: ('4', True, False),
    43: ('5', False, False), 44: ('5', True, False),
    45: ('6', False, False), 46: ('6', True, False),
    47: ('7', False, False),
    
    48: ('8', False, False), 49: ('8', True, False),
    50: ('9', False, False), 51: ('9', True, False),
    52: ('0', False, False),
    53: ('q', False, False), 54: ('q', True, False),
    55: ('w', False, False), 56: ('w', True, False),
    57: ('e', False, False), 58: ('e', True, False),
    59: ('r', False, False),

    60: ('t', False, False), 61: ('t', True, False),
    62: ('y', False, False), 63: ('y', True, False),
    64: ('u', False, False),
    65: ('i', False, False), 66: ('i', True, False),
    67: ('o', False, False), 68: ('o', True, False),
    69: ('p', False, False), 70: ('p', True, False),
    71: ('a', False, False),

    72: ('s', False, False), 73: ('s', True, False),
    74: ('d', False, False), 75: ('d', True, False),
    76: ('f', False, False),
    77: ('g', False, False), 78: ('g', True, False),
    79: ('h', False, False), 80: ('h', True, False),
    81: ('j', False, False), 82: ('j', True, False),
    83: ('k', False, False),

    84: ('l', False, False), 85: ('l', True, False),
    86: ('z', False, False), 87: ('z', True, False),
    88: ('x', False, False),
    89: ('c', False, False), 90: ('c', True, False),
    91: ('v', False, False), 92: ('v', True, False),
    93: ('b', False, False), 94: ('b', True, False),
    95: ('n', False, False),
    
    96: ('m', False, False)
}

# 88-key extensions
SUB_BASS_MAP = {
    21: ('1', False, True), 22: ('2', False, True), 23: ('3', False, True), 24: ('4', False, True),
    25: ('5', False, True), 26: ('6', False, True), 27: ('7', False, True), 28: ('8', False, True),
    29: ('9', False, True), 30: ('0', False, True), 31: ('q', False, True), 32: ('w', False, True),
    33: ('e', False, True), 34: ('r', False, True), 35: ('t', False, True)
}

HIGH_TREBLE_MAP = {
    97: ('y', False, True), 98: ('u', False, True), 99: ('i', False, True), 100: ('o', False, True),
    101: ('p', False, True), 102: ('a', False, True), 103: ('s', False, True), 104: ('d', False, True),
    105: ('f', False, True), 106: ('g', False, True), 107: ('h', False, True), 108: ('j', False, True)
}

DEFAULT_61_MAP = dict(BASE_61_MAP)
DEFAULT_88_MAP = dict(BASE_61_MAP)
DEFAULT_88_MAP.update(SUB_BASS_MAP)
DEFAULT_88_MAP.update(HIGH_TREBLE_MAP)

def is_black_note(pitch):
    return pitch % 12 in [1, 3, 6, 8, 10]


class RobloxPianoApp:
    def __init__(self, main_window):
        self.win = main_window
        self.win.title("MKSR - MIDI Keyboard Support for Roblox")
        self.win.geometry("850x700")
        self.win.resizable(True, True)

        self.device = None
        self.selected_device = tk.StringVar()
        
        self.use_sustain = tk.BooleanVar(value=True)
        self.theme_choice = tk.StringVar(value="Light")
        self.release_delay = tk.DoubleVar(value=0.0)
        self.delay_label = tk.StringVar(value="0.00s")
        
        self.sustain_active = False
        self.playing_song = False
        self.player_thread = None
        self.song_events = []
        self.track_position = 0
        self.active_offsets = {}
        self.is_running = True
        self.active_keys = {}

        self.layout_type = '61'
        self.key_bindings = {}
        self.load_default_map()

        self.ui_style = ttk.Style()
        
        self.build_interface()
        self.apply_theme()
        self.refresh_devices()
        self.win.protocol("WM_DELETE_WINDOW", self.on_close)

    def load_default_map(self):
        if self.layout_type == '61':
            self.key_bindings = dict(DEFAULT_61_MAP)
        else:
            self.key_bindings = dict(DEFAULT_88_MAP)

    def build_interface(self):
        self.tabs = ttk.Notebook(self.win)
        self.tabs.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        live_tab = ttk.Frame(self.tabs)
        self.tabs.add(live_tab, text="🎹 Live Play")
        self.setup_live_tab(live_tab)

        auto_tab = ttk.Frame(self.tabs)
        self.tabs.add(auto_tab, text="▶ Auto Play")
        self.setup_auto_tab(auto_tab)

        map_tab = ttk.Frame(self.tabs)
        self.tabs.add(map_tab, text="🎛️ Maps")
        self.setup_map_tab(map_tab)

        settings_tab = ttk.Frame(self.tabs)
        self.tabs.add(settings_tab, text="⚙️ Settings")
        self.setup_settings_tab(settings_tab)

    def setup_live_tab(self, parent):
        self.status_box = ttk.LabelFrame(parent, text="Status", padding=15)
        self.status_box.pack(fill=tk.X, pady=10, padx=10)

        self.status_txt = tk.StringVar(value="Ready - Select a device in Settings to connect")
        ttk.Label(self.status_box, textvariable=self.status_txt, font=('Arial', 10, 'bold')).pack(anchor='w')

        self.hint_lbl = ttk.Label(parent, text="Connect your MIDI keyboard in Settings and start playing!",
                                  font=('Arial', 12), foreground="gray")
        self.hint_lbl.pack(pady=50)

    def setup_auto_tab(self, parent):
        file_panel = ttk.Frame(parent)
        file_panel.pack(fill=tk.X, pady=10, padx=10)
        ttk.Label(file_panel, text="Song File:").pack(side=tk.LEFT, padx=5)
        self.midi_path = tk.StringVar()
        ttk.Entry(file_panel, textvariable=self.midi_path, width=40).pack(side=tk.LEFT, padx=5)
        ttk.Button(file_panel, text="Browse...", command=self.browse_midi).pack(side=tk.LEFT, padx=5)

        controls_panel = ttk.Frame(parent)
        controls_panel.pack(pady=10)
        ttk.Button(controls_panel, text="⏮ Rewind", command=self.rewind_midi).pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_panel, text="⏪ Back", command=self.back_midi).pack(side=tk.LEFT, padx=5)
        self.btn_play = ttk.Button(controls_panel, text="▶ Play", command=self.play_midi)
        self.btn_play.pack(side=tk.LEFT, padx=5)
        self.btn_stop = ttk.Button(controls_panel, text="⏹ Stop", command=self.stop_midi, state=tk.DISABLED)
        self.btn_stop.pack(side=tk.LEFT, padx=5)
        ttk.Button(controls_panel, text="⏩ Forward", command=self.forward_midi).pack(side=tk.LEFT, padx=5)

        self.progress_txt = tk.StringVar(value="Position: 0 / 0")
        ttk.Label(parent, textvariable=self.progress_txt).pack(pady=5)
        self.player_msg = tk.StringVar(value="Load a MIDI file to start.")
        ttk.Label(parent, textvariable=self.player_msg, foreground="blue").pack(pady=5)

    def setup_map_tab(self, parent):
        top_bar = ttk.Frame(parent)
        top_bar.pack(fill=tk.X, pady=10, padx=10)

        ttk.Label(top_bar, text="Layout:").pack(side=tk.LEFT, padx=5)
        self.layout_choice = tk.StringVar(value="61 Keys")
        layout_dropdown = ttk.Combobox(top_bar, textvariable=self.layout_choice,
                                       values=["61 Keys", "88 Keys"], state="readonly", width=10)
        layout_dropdown.pack(side=tk.LEFT, padx=5)
        layout_dropdown.bind("<<ComboboxSelected>>", self.on_layout_changed)

        ttk.Button(top_bar, text="Reset to Default", command=self.reset_mapping).pack(side=tk.LEFT, padx=20)

        canvas_box = ttk.Frame(parent)
        canvas_box.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.scrollbar = ttk.Scrollbar(canvas_box, orient=tk.HORIZONTAL)
        self.scrollbar.pack(side=tk.BOTTOM, fill=tk.X)

        self.canvas = tk.Canvas(canvas_box, bg='white', highlightthickness=1, 
                                highlightbackground='gray', xscrollcommand=self.scrollbar.set)
        self.canvas.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.scrollbar.config(command=self.canvas.xview)

        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<Configure>", lambda ev: self.draw_keyboard())

        self.draw_keyboard()

    def setup_settings_tab(self, parent):
        midi_group = ttk.LabelFrame(parent, text="MIDI Configuration", padding=10)
        midi_group.pack(fill=tk.X, pady=5, padx=10)

        ttk.Label(midi_group, text="MIDI Input Device:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        self.device_dropdown = ttk.Combobox(midi_group, textvariable=self.selected_device, state="readonly", width=30)
        self.device_dropdown.grid(row=0, column=1, padx=5, pady=5, sticky='w')
        ttk.Button(midi_group, text="Refresh", command=self.refresh_devices).grid(row=0, column=2, padx=5, pady=5)
        ttk.Button(midi_group, text="Connect", command=self.connect_midi).grid(row=0, column=3, padx=5, pady=5)

        pref_group = ttk.LabelFrame(parent, text="Preferences & Controls", padding=10)
        pref_group.pack(fill=tk.X, pady=5, padx=10)

        ttk.Checkbutton(pref_group, text="Enable Sustain Pedal (Sustain Pedal -> Spacebar)", 
                        variable=self.use_sustain).grid(row=0, column=0, columnspan=3, pady=5, sticky='w')

        ttk.Label(pref_group, text="Release Delay:").grid(row=1, column=0, padx=5, pady=5, sticky='w')
        delay_slider = ttk.Scale(pref_group, from_=0.0, to=0.5, variable=self.release_delay, 
                                 orient=tk.HORIZONTAL, length=180, command=self.update_delay_label)
        delay_slider.grid(row=1, column=1, padx=5, pady=5, sticky='w')
        ttk.Label(pref_group, textvariable=self.delay_label, font=('Arial', 9, 'bold'), width=8).grid(row=1, column=2, padx=5, pady=5, sticky='w')

        style_group = ttk.LabelFrame(parent, text="Appearance", padding=10)
        style_group.pack(fill=tk.X, pady=5, padx=10)

        ttk.Label(style_group, text="Theme:").grid(row=0, column=0, padx=5, pady=5, sticky='w')
        theme_dropdown = ttk.Combobox(style_group, textvariable=self.theme_choice, values=["Light", "Dark"], state="readonly", width=15)
        theme_dropdown.grid(row=0, column=1, padx=5, pady=5, sticky='w')
        theme_dropdown.bind("<<ComboboxSelected>>", lambda ev: self.apply_theme())

        tool_group = ttk.LabelFrame(parent, text="Utilities", padding=10)
        tool_group.pack(fill=tk.X, pady=5, padx=10)

        ttk.Button(tool_group, text="Release All Held Keys / Reset Modifiers", command=self.panic_release_all).pack(side=tk.LEFT, padx=5)

        credits_group = ttk.LabelFrame(parent, text="Credits & Feedback", padding=10)
        credits_group.pack(fill=tk.X, pady=5, padx=10)

        ttk.Label(credits_group, text="Created by: whatthesigma8875", font=('Arial', 9, 'bold')).pack(anchor='w', pady=2)
        ttk.Label(credits_group, text="Got a suggestion? dm me!", font=('Arial', 9, 'italic')).pack(anchor='w', pady=2)

    def update_delay_label(self, val):
        self.delay_label.set(f"{float(val):.2f}s")

    def apply_theme(self):
        mode = self.theme_choice.get()
        if mode == "Dark":
            bg = "#2d2d2d"
            fg = "#ffffff"
            field_bg = "#3c3f41"
            self.win.configure(bg=bg)
            
            self.ui_style.theme_use('clam')
            self.ui_style.configure(".", background=bg, foreground=fg, fieldbackground=field_bg)
            self.ui_style.configure("TLabel", background=bg, foreground=fg)
            self.ui_style.configure("TLabelframe", background=bg, foreground=fg)
            self.ui_style.configure("TLabelframe.Label", background=bg, foreground=fg)
            self.ui_style.configure("TButton", background="#3c3f41", foreground=fg)
            self.ui_style.configure("TCheckbutton", background=bg, foreground=fg)
            self.ui_style.configure("TNotebook", background=bg)
            self.ui_style.configure("TNotebook.Tab", background="#3c3f41", foreground=fg)
            self.canvas.configure(bg="#1e1e1e")
        else:
            self.win.configure(bg="#f0f0f0")
            self.ui_style.theme_use('default')
            self.canvas.configure(bg="white")
        
        self.draw_keyboard()

    def panic_release_all(self):
        try:
            keyboard.release('shift')
            keyboard.release('ctrl')
            keyboard.release('space')
            for held_char, _, _ in self.active_keys.values():
                keyboard.release(held_char)
            self.active_keys.clear()
            self.status_txt.set("✓ All active modifiers and held keys released")
        except Exception as err:
            self.status_txt.set(f"Error resetting keys: {err}")

    def draw_keyboard(self):
        self.canvas.delete("all")
        
        note_range = list(range(36, 97)) if self.layout_type == '61' else list(range(21, 109))

        white_keys = [n for n in note_range if not is_black_note(n)]
        black_keys = [n for n in note_range if is_black_note(n)]

        min_w = 28 if self.layout_type == '88' else 24
        w_width = max(min_w, self.canvas.winfo_width() / max(1, len(white_keys)))
        
        w_height = max(180, self.canvas.winfo_height() * 0.75)
        b_width = w_width * 0.65
        b_height = w_height * 0.6

        full_width = len(white_keys) * w_width
        self.canvas.config(scrollregion=(0, 0, full_width, w_height + 20))

        self.white_rects = {}
        self.black_rects = {}

        dark_mode = self.theme_choice.get() == "Dark"
        w_fill = '#3a3a3a' if dark_mode else 'white'
        w_text = 'white' if dark_mode else 'black'
        b_fill = '#111111' if dark_mode else 'black'
        b_text = 'white'

        for idx, pitch in enumerate(white_keys):
            x1 = idx * w_width
            y1 = 0
            x2 = x1 + w_width
            y2 = w_height
            rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill=w_fill, outline='gray', width=1)
            self.white_rects[pitch] = (rect, x1, y1, x2, y2)

            key_char, shift, ctrl = self.key_bindings.get(pitch, ('?', False, False))
            tag = key_char
            if ctrl:
                tag = '_' + tag
            if shift:
                tag = '^' + tag
            cx = (x1 + x2) / 2
            cy = y2 - 15
            f_size = max(9, int(w_width / 3))
            self.canvas.create_text(cx, cy, text=tag, font=('Arial', f_size, 'bold'), fill=w_text)

        for idx in range(len(white_keys) - 1):
            curr_pitch = white_keys[idx]
            next_pitch = white_keys[idx+1]
            if next_pitch - curr_pitch == 2:
                b_pitch = curr_pitch + 1
                if b_pitch in black_keys:
                    cx = (idx + 1) * w_width
                    x1 = cx - b_width / 2
                    y1 = 0
                    x2 = cx + b_width / 2
                    y2 = b_height
                    rect = self.canvas.create_rectangle(x1, y1, x2, y2, fill=b_fill, outline='gray', width=1)
                    self.black_rects[b_pitch] = (rect, x1, y1, x2, y2)

                    key_char, shift, ctrl = self.key_bindings.get(b_pitch, ('?', False, False))
                    tag = key_char
                    if ctrl:
                        tag = '_' + tag
                    if shift:
                        tag = '^' + tag
                    cx = (x1 + x2) / 2
                    cy = y2 - 12
                    f_size = max(8, int(b_width / 2.5))
                    self.canvas.create_text(cx, cy, text=tag, font=('Arial', f_size, 'bold'), fill=b_text)

    def on_canvas_click(self, ev):
        click_x = self.canvas.canvasx(ev.x)
        click_y = self.canvas.canvasy(ev.y)

        for pitch, (rect, x1, y1, x2, y2) in self.black_rects.items():
            if x1 <= click_x <= x2 and y1 <= click_y <= y2:
                self.edit_key(pitch)
                return
        for pitch, (rect, x1, y1, x2, y2) in self.white_rects.items():
            if x1 <= click_x <= x2 and y1 <= click_y <= y2:
                self.edit_key(pitch)
                return

    def edit_key(self, pitch):
        curr_char, shift, ctrl = self.key_bindings.get(pitch, ('?', False, False))

        msg = f"Enter new key for MIDI note {pitch} (current: {curr_char})"
        new_char = simpledialog.askstring("Edit Mapping", msg, initialvalue=curr_char)
        if new_char is None:
            return
        new_char = '?' if len(new_char) == 0 else new_char[0]

        self.key_bindings[pitch] = (new_char, shift, ctrl)
        self.draw_keyboard()

    def on_layout_changed(self, ev):
        choice = self.layout_choice.get()
        self.layout_type = '61' if choice == "61 Keys" else '88'
        self.load_default_map()
        self.draw_keyboard()

    def reset_mapping(self):
        self.load_default_map()
        self.draw_keyboard()

    # Hardware key triggering
    def get_key_from_map(self, pitch):
        return self.key_bindings.get(pitch, (None, False, False))

    def handle_note_on(self, pitch):
        key_char, shift, ctrl = self.get_key_from_map(pitch)
        if key_char is None or key_char == '?':
            return
        
        try:
            if shift:
                for active_pitch, (held_char, held_shift, held_ctrl) in list(self.active_keys.items()):
                    if held_char == key_char and not held_shift:
                        keyboard.release(held_char)

            if not shift:
                try:
                    keyboard.release('shift')
                except:
                    pass

            if not ctrl:
                try:
                    keyboard.release('ctrl')
                except:
                    pass

            if shift:
                keyboard.press('shift')
            if ctrl:
                keyboard.press('ctrl')
                
            keyboard.press(key_char)
            self.active_keys[pitch] = (key_char, shift, ctrl)
            
        except Exception as err:
            print(f"Note on error: {err}")

    def handle_note_off(self, pitch):
        if pitch in self.active_keys:
            key_char, shift, ctrl = self.active_keys.pop(pitch)
            wait_time = self.release_delay.get()
            
            def release_task():
                if wait_time > 0:
                    time.sleep(wait_time)
                try:
                    keyboard.release(key_char)
                    if shift:
                        keyboard.release('shift')
                    if ctrl:
                        keyboard.release('ctrl')
                except Exception as err:
                    print(f"Note off error: {err}")

            if wait_time > 0:
                threading.Thread(target=release_task, daemon=True).start()
            else:
                release_task()

    def handle_sustain(self, raw_val):
        if not self.use_sustain.get():
            return
        is_pressed = raw_val >= 64
        try:
            if is_pressed and not self.sustain_active:
                keyboard.press('space')
                self.sustain_active = True
            elif not is_pressed and self.sustain_active:
                keyboard.release('space')
                self.sustain_active = False
        except Exception as err:
            print(f"Sustain error: {err}")

    def refresh_devices(self):
        try:
            found_ports = mido.get_input_names()
            if not found_ports:
                try:
                    import rtmidi
                    rt = rtmidi.MidiIn()
                    found_ports = rt.get_ports()
                    rt.close_port()
                except:
                    pass
            self.device_dropdown['values'] = found_ports
            if found_ports:
                self.device_dropdown.current(0)
                self.selected_device.set(found_ports[0])
                self.status_txt.set(f"Found {len(found_ports)} device(s) - Click Connect")
            else:
                self.selected_device.set("")
                self.status_txt.set("No MIDI devices found")
        except Exception as err:
            self.status_txt.set(f"Error scanning: {err}")

    def connect_midi(self):
        if self.device:
            try:
                self.device.close()
            except:
                pass
            self.device = None

        target_port = self.selected_device.get()
        if not target_port:
            self.status_txt.set("No MIDI device selected")
            return False

        try:
            self.device = mido.open_input(target_port, callback=self.midi_callback)
            self.status_txt.set(f"✓ Connected to {target_port}")
            return True
        except Exception as err:
            self.status_txt.set(f"✗ Connection failed: {err}")
            return False

    def midi_callback(self, msg):
        try:
            if msg.type == 'note_on':
                if msg.velocity > 0:
                    self.handle_note_on(msg.note)
                else:
                    self.handle_note_off(msg.note)
            elif msg.type == 'note_off':
                self.handle_note_off(msg.note)
            elif msg.type == 'control_change' and msg.control == 64:
                self.handle_sustain(msg.value)
        except Exception as err:
            print(f"MIDI callback error: {err}")

    def browse_midi(self):
        selected_file = filedialog.askopenfilename(
            filetypes=[("MIDI files", "*.mid *.midi"), ("All files", "*.*")]
        )
        if selected_file:
            self.midi_path.set(selected_file)
            self.load_midi_file(selected_file)

    def load_midi_file(self, path):
        try:
            m_file = mido.MidiFile(path)
            self.song_events = []
            for track in m_file.tracks:
                ticks = 0
                for msg in track:
                    ticks += msg.time
                    if msg.type in ['note_on', 'note_off']:
                        self.song_events.append((ticks, msg.type, msg.note, msg.velocity))
            self.song_events.sort(key=lambda item: item[0])
            self.track_position = 0
            self.player_msg.set(f"Loaded: {path.split('/')[-1]} ({len(self.song_events)} events)")
            self.progress_txt.set(f"Position: 0 / {len(self.song_events)}")
        except Exception as err:
            self.player_msg.set(f"Error loading: {err}")

    def play_midi(self):
        if not self.song_events:
            self.player_msg.set("No MIDI file loaded!")
            return
        if self.playing_song:
            return

        self.playing_song = True
        self.btn_play.config(state=tk.DISABLED)
        self.btn_stop.config(state=tk.NORMAL)
        self.player_msg.set("Playing...")

        self.player_thread = threading.Thread(target=self._play_loop, daemon=True)
        self.player_thread.start()

    def _play_loop(self):
        if not self.song_events:
            return

        tempo = 500000
        ticks_per_beat = 480
        sec_per_tick = (tempo / 1_000_000) / ticks_per_beat

        events = self.song_events
        start_time = time.time()
        self.active_offsets = {}

        while self.playing_song and self.track_position < len(events):
            elapsed = time.time() - start_time
            while self.track_position < len(events):
                evt_ticks, evt_type, pitch, vel = events[self.track_position]
                target_sec = evt_ticks * sec_per_tick
                if target_sec > elapsed:
                    break

                if evt_type == 'note_on' and vel > 0:
                    self.handle_note_on(pitch)
                    self.active_offsets[pitch] = True
                elif evt_type == 'note_off' or (evt_type == 'note_on' and vel == 0):
                    self.handle_note_off(pitch)
                    if pitch in self.active_offsets:
                        del self.active_offsets[pitch]

                self.track_position += 1
                self.win.after(0, lambda pos=self.track_position: self.progress_txt.set(f"Position: {pos} / {len(events)}"))

            time.sleep(0.001)

        if not self.playing_song:
            for pitch in list(self.active_offsets.keys()):
                self.handle_note_off(pitch)
            self.active_offsets.clear()

        self.win.after(0, self._playback_finished)

    def _playback_finished(self):
        self.playing_song = False
        self.btn_play.config(state=tk.NORMAL)
        self.btn_stop.config(state=tk.DISABLED)
        if self.track_position >= len(self.song_events):
            self.player_msg.set("Playback finished.")
        else:
            self.player_msg.set("Playback stopped.")

    def stop_midi(self):
        if self.playing_song:
            self.playing_song = False
            if self.player_thread and self.player_thread.is_alive():
                self.player_thread.join(timeout=0.5)
            self.btn_play.config(state=tk.NORMAL)
            self.btn_stop.config(state=tk.DISABLED)
            self.player_msg.set("Stopped.")

    def rewind_midi(self):
        self.stop_midi()
        self.track_position = 0
        self.progress_txt.set(f"Position: 0 / {len(self.song_events)}")
        self.player_msg.set("Rewound to start.")

    def back_midi(self):
        self.track_position = max(0, self.track_position - 100)
        self.progress_txt.set(f"Position: {self.track_position} / {len(self.song_events)}")

    def forward_midi(self):
        self.track_position = min(len(self.song_events), self.track_position + 100)
        self.progress_txt.set(f"Position: {self.track_position} / {len(self.song_events)}")

    def on_close(self):
        self.is_running = False
        self.stop_midi()
        if self.device:
            try:
                self.device.close()
            except:
                pass
        self.panic_release_all()
        self.win.destroy()

if __name__ == "__main__":
    app_window = tk.Tk()
    app = RobloxPianoApp(app_window)
    app_window.mainloop()