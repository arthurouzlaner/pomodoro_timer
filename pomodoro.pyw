import ctypes
import importlib.util
import os
import shutil
import tkinter as tk
import time
import sys
from functools import partial
from tkinter import filedialog, messagebox
from PIL import Image, ImageOps, ImageTk

def _prepare_runtime():
    source = r"C:\Dropbox\Python\my_packages\pomodoro" + "\\"
    if not getattr(sys, "frozen", False):
        return source
    bundle = getattr(sys, "_MEIPASS", os.path.dirname(source))
    data = os.path.join(os.environ.get("APPDATA", os.path.dirname(sys.executable)), "Pomodoro")
    os.makedirs(data, exist_ok=True)
    for folder in ("icons", "ongoing_icons", "type_icons", "sounds"):
        src = os.path.join(bundle, folder)
        dest = os.path.join(data, folder)
        os.makedirs(dest, exist_ok=True)
        if not os.path.isdir(src):
            continue
        for name in os.listdir(src):
            src_file = os.path.join(src, name)
            dest_file = os.path.join(dest, name)
            if os.path.isfile(src_file) and not os.path.isfile(dest_file):
                shutil.copy2(src_file, dest_file)
    done_sound = os.path.join(bundle, "Hallelujah.mp3")
    done_dest = os.path.join(data, "Hallelujah.mp3")
    if os.path.isfile(done_sound) and not os.path.isfile(done_dest):
        shutil.copy2(done_sound, done_dest)
    ini_path = os.path.join(data, "pomodoros.ini")
    if not os.path.isfile(ini_path):
        break_sound = os.path.join(data, "sounds", "break.mp3")
        lines = [
            "[numbers]",
            "",
            "[Times]",
            "break = 5",
            "cycle = 4",
            "auto_cycle = False",
            "show_ongoing = False",
            "checklist = True",
            "",
            "[Sounds]",
            "volume = 80",
            "pomodoro = " + done_dest,
        ]
        if os.path.isfile(break_sound):
            lines.append("break = " + break_sound)
        lines.extend([
            "",
            "[Pomodoro Types]",
            "",
            "[Goals]",
            "pomodoro = 6",
            "",
            "[Ongoing Tasks]",
            "",
            "[Checklist]",
            "1 = Define a task to complete with a seed of doubt",
            "2 = Breath Bubble",
            "3 = Prepare a distraction list",
            "",
        ])
        with open(ini_path, "w", encoding="utf-8") as handle:
            handle.write("\n".join(lines))
    os.environ["POMODOROS_INI"] = ini_path
    return data + "\\"

POMODORO_FOLDER_PREFIX = _prepare_runtime()
from tk_utils import BG_COLOR, add_icon, add_frame, add_image_button, add_tooltip, get_tk, resize_to_content
from file_utils import delete_file, get_images, get_filename_no_extension
from config_utils import NUMBERS, POMODOROS_CONFIG
from mode import Mode
from pomodoro_engine import PomodoroEngine, Scheduler
from windows_utils import ensure_single_instance

ICONS_DIR = POMODORO_FOLDER_PREFIX + "icons\\"
ONGOING_ICONS_DIR = POMODORO_FOLDER_PREFIX + "ongoing_icons"
TYPE_ICONS_DIR = POMODORO_FOLDER_PREFIX + "type_icons"
SOUNDS_DIR = POMODORO_FOLDER_PREFIX + "sounds"
with Image.open(ICONS_DIR + "pomodoro.png") as _standard_icon:
    ICON_SIZE = _standard_icon.size
_TIMER_DONE_MP3 = POMODORO_FOLDER_PREFIX + "Hallelujah.mp3"
_MCI_ALIAS = "pomo_hal"
APP_MUTEX_NAME = os.environ.get("POMODORO_MUTEX") or "PomodoroApp_SingleInstance_Mutex"
TITLE = "Pomodoro Timer"
ONGOING_SECTION = "Ongoing Tasks"
TYPES_SECTION = "Pomodoro Types"
HIDDEN_SECTION = "Hidden Types"
TIMES_SECTION = "Times"
GOALS_SECTION = "Goals"
SOUNDS_SECTION = "Sounds"
LABELS_SECTION = "Icon Labels"
ORDER_SECTION = "Order"
APPEARANCE_SECTION = "Appearance"
BACKGROUND_IMAGE = POMODORO_FOLDER_PREFIX + "background.png"
CHECKLIST_SECTION = "Checklist"
CHECKLIST_TYPES_SECTION = "Checklist Types"
DEFAULT_CHECKLIST = (
    "Define a task to complete with a seed of doubt",
    "Breath Bubble",
    "Prepare a distraction list",
)
ICON_OVERRIDES_DIR = POMODORO_FOLDER_PREFIX + "icon_overrides"
IDLE_ICON = ICONS_DIR + "idle.png"

ok, _mutex_handle = ensure_single_instance(APP_MUTEX_NAME, TITLE, close_existing=False)
if not ok:
    sys.exit(0)

FONT_18, BOLD_FONT_12 = ("Segoe UI", 18), ("Segoe UI", 12, "bold")

def _separate_taskbar():
    shell32 = ctypes.windll.shell32
    shell32.SetCurrentProcessExplicitAppUserModelID.argtypes = [ctypes.c_wchar_p]
    shell32.SetCurrentProcessExplicitAppUserModelID.restype = ctypes.HRESULT
    shell32.SetCurrentProcessExplicitAppUserModelID("Pomodoro.Timer")

def _use_taskbar_icon(root, png_path):
    ico_path = os.path.join(os.environ.get("TEMP", "."), f"pomodoro_taskbar_{time.time_ns()}.ico")
    with Image.open(png_path) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGBA")
    bounds = image.getbbox()
    if bounds:
        image = image.crop(bounds)
    side = max(image.size)
    fitted = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    fitted.paste(image, ((side - image.width) // 2, (side - image.height) // 2), image)
    sizes = [(size, size) for size in (16, 32, 48, 64, 128, 256) if size <= side]
    if (side, side) not in sizes:
        sizes.append((side, side))
    fitted.save(ico_path, format="ICO", sizes=sizes)
    user32 = ctypes.windll.user32
    user32.LoadImageW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
    user32.LoadImageW.restype = ctypes.c_void_p
    user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    user32.GetAncestor.restype = ctypes.c_void_p
    user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_void_p]
    user32.SendMessageW.restype = ctypes.c_void_p
    user32.DestroyIcon.argtypes = [ctypes.c_void_p]
    big_px = max(size for size, _size in sizes)
    big = user32.LoadImageW(None, ico_path, 1, big_px, big_px, 0x10)
    root.update_idletasks()
    hwnd = user32.GetAncestor(root.winfo_id(), 2) or root.winfo_id()
    root.iconbitmap(default=ico_path)
    if big:
        user32.SendMessageW(hwnd, 0x0080, 1, big)
        user32.SendMessageW(hwnd, 0x0080, 0, big)
    for handle in getattr(_use_taskbar_icon, "icons", []):
        user32.DestroyIcon(handle)
    _use_taskbar_icon.icons = [big] if big else []
    previous_path = getattr(_use_taskbar_icon, "path", None)
    _use_taskbar_icon.path = ico_path
    if previous_path and previous_path != ico_path and os.path.isfile(previous_path):
        try:
            os.remove(previous_path)
        except OSError:
            pass

class _GUID(ctypes.Structure):
    _fields_ = (
        ("Data1", ctypes.c_ulong),
        ("Data2", ctypes.c_ushort),
        ("Data3", ctypes.c_ushort),
        ("Data4", ctypes.c_ubyte * 8),
    )

def _taskbar_progress_api():
    api = getattr(_taskbar_progress_api, "api", None)
    if api is not None:
        return api or None
    ole32 = ctypes.windll.ole32
    ole32.CoInitializeEx.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    ole32.CoInitializeEx.restype = ctypes.c_long
    ole32.CoInitializeEx(None, 2)
    ole32.CLSIDFromString.argtypes = [ctypes.c_wchar_p, ctypes.POINTER(_GUID)]
    ole32.CLSIDFromString.restype = ctypes.c_long
    clsid = _GUID()
    iid = _GUID()
    ole32.CLSIDFromString("{56FDF344-FD6D-11d0-958A-006097C9A090}", ctypes.byref(clsid))
    ole32.CLSIDFromString("{EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF}", ctypes.byref(iid))
    obj = ctypes.c_void_p()
    ole32.CoCreateInstance.argtypes = [
        ctypes.POINTER(_GUID), ctypes.c_void_p, ctypes.c_ulong,
        ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
    ]
    ole32.CoCreateInstance.restype = ctypes.c_long
    hr = ole32.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(obj))
    if hr != 0 or not obj.value:
        _taskbar_progress_api.api = False
        return None
    methods = ctypes.cast(obj, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
    ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(methods[3])(obj)
    set_value = ctypes.WINFUNCTYPE(
        ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulonglong, ctypes.c_ulonglong,
    )(methods[9])
    set_state = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int)(methods[10])
    _taskbar_progress_api.api = (obj, set_value, set_state)
    return _taskbar_progress_api.api

def _set_taskbar_progress(root, completed, total, state):
    api = _taskbar_progress_api()
    if not api:
        return
    obj, set_value, set_state = api
    user32 = ctypes.windll.user32
    user32.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    user32.GetAncestor.restype = ctypes.c_void_p
    hwnd = user32.GetAncestor(root.winfo_id(), 2) or root.winfo_id()
    shown = state if total > 0 else 0
    if getattr(_set_taskbar_progress, "state", None) != shown:
        set_state(obj, hwnd, shown)
        _set_taskbar_progress.state = shown
    if total > 0:
        set_value(obj, hwnd, max(0, int(completed)), int(total))

def _mci_send(cmd: str) -> int:
    return ctypes.windll.winmm.mciSendStringW(cmd, None, 0, None)

def _stop_timer_done_sound():
    _mci_send(f"close {_MCI_ALIAS} wait")

def _play_timer_done_mp3(path: str, volume: int):
    if not os.path.isfile(path):
        return
    norm = os.path.normpath(path).replace("\\", "/")
    _mci_send(f"close {_MCI_ALIAS} wait")
    if _mci_send(f'open "{norm}" type mpegvideo alias {_MCI_ALIAS}') != 0:
        return
    level = max(0, min(100, int(volume))) * 10
    _mci_send(f"setaudio {_MCI_ALIAS} volume to {level}")
    _mci_send(f"play {_MCI_ALIAS}")

class CustomMode:
    def __init__(self, name, minutes):
        self.minutes = minutes
        self.emoji = name
        self.text = name
        self.bg = "red"
    def is_work(self):
        return True

class TkScheduler(Scheduler):
    def __init__(self, root: tk.Tk):
        self.root = root
    def call_later(self, ms: int, fn):
        return self.root.after(ms, fn)
    def cancel(self, handle):
        self.root.after_cancel(handle)
    def now(self) -> float:
        return time.monotonic()

class PomodoroApp:
    def __init__(self):
        _separate_taskbar()
        self.root = get_tk(TITLE, POMODOROS_CONFIG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.attributes("-topmost", True)
        self.root.bind("<F5>", lambda event: self._refresh_data())
        self.root.bind("<Configure>", self._on_background_configure, add="+")
        self._refresh_taskbar_icon()

        self.countdown_var = tk.StringVar(value="Idle")
        self.pomo_count_var = tk.StringVar()

        self.current_ongoing_task = None
        self.session_total_seconds = 0

        self._start_handlers = []
        self._stop_handlers = []
        self._pause_handlers = []
        self._resume_handlers = []
        self._close_handlers = []
        self._setting_checks = []
        self.auto_cycle_var = tk.BooleanVar(value=POMODOROS_CONFIG.get_boolean_value(TIMES_SECTION, "auto_cycle"))
        self.show_ongoing_var = tk.BooleanVar(value=self._show_ongoing())
        self.checklist_var = tk.BooleanVar(value=self._checklist_enabled())
        self._restart_work = None
        self._cycle_done = 0
        self._cycle_type = None

        self.frame = add_frame(self.root)
        header = tk.Frame(self.frame)
        header.pack(fill=tk.X)
        tk.Button(header, text="⚙️", command=self._open_settings, font=("Segoe UI Emoji", 12), bd=0, padx=2, pady=0).pack(side=tk.LEFT)
        tk.Label(self.frame, textvariable=self.countdown_var, font=FONT_18).pack(pady=(0, 8))

        btns = add_frame(self.frame)
        self.types_row = btns
        self._builtin_limit_buttons = {}
        self._custom_limit_buttons = {}
        self._reorder_top = False
        self._reorder_bottom = False
        self._pomodoro_holder = None
        self.movable_types_frame = tk.Frame(btns)
        self.movable_types_frame.pack(side=tk.LEFT)
        self._pack_pomodoro_button()
        add_image_button(btns, ICONS_DIR + "break.png", self.start_break).pack(side=tk.LEFT, padx=2)
        self.pause_button = tk.Button(
            btns,
            text="⏸",
            command=self._toggle_pause,
            font=("Segoe UI Emoji", 12),
            bd=1,
            width=2,
        )
        self.pause_button.pack(side=tk.LEFT, padx=2)

        self.ongoing_icons_frame = add_frame(self.frame)
        self.counters_frame = add_frame(self.frame)
        tk.Label(self.counters_frame, textvariable=self.pomo_count_var, font=BOLD_FONT_12).pack()

        self.ongoing_frame = add_frame(self.frame)
        os.makedirs(ONGOING_ICONS_DIR, exist_ok=True)

        self.engine = PomodoroEngine(TkScheduler(self.root))

        self.engine.on_started = self._engine_started
        self.engine.on_tick = self._engine_tick
        self.engine.on_completed = self._engine_completed
        self.engine.on_stopped = self._engine_stopped

        self._update_pause_button()
        self._refresh_data()
        self._fit_window()
        _install_local_handlers(self)

    def _open_settings(self):
        window = getattr(self, "_settings_window", None)
        if window is not None and window.winfo_exists():
            window.lift()
            window.focus_force()
            return
        window = tk.Toplevel(self.root)
        window.title("Settings")
        window.attributes("-topmost", True)
        window.resizable(False, False)
        window.transient(self.root)
        for index, (label, variable) in enumerate(self._setting_checks):
            tk.Checkbutton(window, text=label, variable=variable).pack(anchor="w", padx=12, pady=(8, 2) if index == 0 else (2, 2))
        tk.Checkbutton(window, text="Auto next step", variable=self.auto_cycle_var, command=self._save_auto_cycle).pack(anchor="w", padx=12, pady=(8, 2) if not self._setting_checks else (2, 2))
        tk.Checkbutton(window, text="Show ongoing pomodoros", variable=self.show_ongoing_var, command=self._save_show_ongoing).pack(anchor="w", padx=12, pady=(2, 2))
        self._pack_checklist_settings(window)
        self._pack_arrange_settings(window)
        self.cycle_size_var = tk.StringVar(value=str(self._cycle_size()))
        self.pomodoro_minutes_var = tk.StringVar(value=str(self._pomodoro_minutes()))
        self.break_minutes_var = tk.StringVar(value=str(self._break_minutes()))
        self._pack_minutes_setting(window, "🍅 per cycle", self.cycle_size_var, self._save_cycle_size, unit="", maximum=20)
        self._pack_minutes_setting(window, "Pomodoro", self.pomodoro_minutes_var, self._save_pomodoro_minutes)
        self._pack_minutes_setting(window, "Break", self.break_minutes_var, self._save_break_minutes)
        self._pack_goal_settings(window)
        self._sound_labels = {}
        self._pack_background_setting(window)
        self._pack_sound_setting(window, "Pomodoro sound", "pomodoro")
        self._pack_sound_setting(window, "Break sound", "break")
        self.volume_var = tk.IntVar(value=self._volume())
        volume_row = tk.Frame(window)
        volume_row.pack(anchor="w", padx=12, pady=(2, 8))
        tk.Label(volume_row, text="Volume", width=16, anchor="w").pack(side=tk.LEFT)
        volume_scale = tk.Scale(volume_row, from_=0, to=100, orient=tk.HORIZONTAL, variable=self.volume_var, showvalue=True, length=140, command=self._save_volume)
        volume_scale.pack(side=tk.LEFT)
        volume_scale.bind("<ButtonRelease-1>", lambda event: self._play_pomodoro_preview())
        volume_scale.bind("<KeyRelease>", lambda event: self._play_pomodoro_preview())
        window.protocol("WM_DELETE_WINDOW", self._close_settings)
        self._settings_window = window
        window.update_idletasks()
        window.geometry(f"+{self.root.winfo_rootx()}+{self.root.winfo_rooty() + self.root.winfo_height()}")

    def _pack_arrange_settings(self, window):
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=(2, 2))
        tk.Label(row, text="Arrange", width=16, anchor="w").pack(side=tk.LEFT)
        self._reorder_top_button = tk.Button(row, text="🔁 Top", command=partial(self._toggle_reorder, "top"), font=("Segoe UI Emoji", 10), bd=1, relief=tk.SUNKEN if self._reorder_top else tk.RAISED)
        self._reorder_top_button.pack(side=tk.LEFT, padx=2)
        self._reorder_bottom_button = tk.Button(row, text="🔁 Bottom", command=partial(self._toggle_reorder, "bottom"), font=("Segoe UI Emoji", 10), bd=1, relief=tk.SUNKEN if self._reorder_bottom else tk.RAISED)
        self._reorder_bottom_button.pack(side=tk.LEFT, padx=2)
        tk.Button(row, text="Add", command=self._open_add_panel).pack(side=tk.LEFT, padx=2)

    def _pack_minutes_setting(self, window, label, variable, save, pady=(2, 2), unit="min", maximum=240):
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=pady)
        tk.Label(row, text=label, width=16, anchor="w").pack(side=tk.LEFT)
        spinbox = tk.Spinbox(row, from_=1, to=maximum, width=5, textvariable=variable)
        spinbox.pack(side=tk.LEFT)
        if unit:
            tk.Label(row, text=unit).pack(side=tk.LEFT, padx=(4, 0))
        spinbox.config(command=save)
        spinbox.bind("<FocusOut>", lambda event: save())
        spinbox.bind("<Return>", lambda event: save())

    def _pomodoro_minutes(self):
        return POMODOROS_CONFIG.get_int_value(TIMES_SECTION, "pomodoro", Mode.POMODORO.minutes)

    def _break_minutes(self):
        return POMODOROS_CONFIG.get_int_value(TIMES_SECTION, "break", Mode.BREAK.minutes)

    def _cycle_size(self):
        return POMODOROS_CONFIG.get_int_value(TIMES_SECTION, "cycle", 4)

    def _read_minutes(self, variable):
        text = variable.get().strip()
        if not text.isdigit():
            return None
        value = int(text)
        if value < 1:
            return None
        return value

    def _save_minutes(self, option, variable, current):
        value = self._read_minutes(variable)
        if value is None or value == current:
            return
        POMODOROS_CONFIG.set_value(TIMES_SECTION, option, value)

    def _save_pomodoro_minutes(self):
        self._save_minutes("pomodoro", self.pomodoro_minutes_var, self._pomodoro_minutes())

    def _save_break_minutes(self):
        self._save_minutes("break", self.break_minutes_var, self._break_minutes())

    def _save_cycle_size(self):
        self._save_minutes("cycle", self.cycle_size_var, self._cycle_size())
        self._update_count_display()

    def _save_auto_cycle(self):
        POMODOROS_CONFIG.set_value(TIMES_SECTION, "auto_cycle", str(self.auto_cycle_var.get()))
        self._update_count_display()

    def _show_ongoing(self):
        if not POMODOROS_CONFIG.has_option(TIMES_SECTION, "show_ongoing"):
            return True
        return POMODOROS_CONFIG.get_boolean_value(TIMES_SECTION, "show_ongoing")

    def _save_show_ongoing(self):
        POMODOROS_CONFIG.set_value(TIMES_SECTION, "show_ongoing", str(self.show_ongoing_var.get()))
        self._update_ongoing_tasks()
        self._fit_window()

    def _pack_checklist_settings(self, window):
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=(2, 2))
        tk.Checkbutton(row, text="Checklist", variable=self.checklist_var, command=self._save_checklist).pack(side=tk.LEFT)
        self._checklist_edit_button = tk.Button(row, text="Edit", command=self._open_checklist_editor)
        if self.checklist_var.get():
            self._checklist_edit_button.pack(side=tk.LEFT, padx=(8, 0))
        self._checklist_types_frame = tk.Frame(window)
        self._checklist_types_frame.pack(anchor="w", padx=24, pady=(0, 2))
        self._rebuild_checklist_type_settings()

    def _checklist_enabled(self):
        return POMODOROS_CONFIG.get_boolean_value(TIMES_SECTION, "checklist")

    def _save_checklist(self):
        enabled = self.checklist_var.get()
        POMODOROS_CONFIG.set_value(TIMES_SECTION, "checklist", str(enabled))
        if enabled:
            self._checklist_edit_button.pack(side=tk.LEFT, padx=(8, 0))
        else:
            self._checklist_edit_button.pack_forget()
        self._rebuild_checklist_type_settings()

    def _checklist_type_choices(self):
        _name, pomodoro_emoji = self._builtin_label("pomodoro")
        yield "pomodoro", pomodoro_emoji
        for key, _icon, _mode, _command, _default in self._builtin_pomodoros():
            if self._is_hidden(key):
                continue
            _builtin_name, builtin_emoji = self._builtin_label(key)
            yield key, builtin_emoji
        for name, _goal, _minutes, emoji in self._custom_types():
            yield name, f"{emoji} {name}"

    def _rebuild_checklist_type_settings(self):
        frame = getattr(self, "_checklist_types_frame", None)
        if frame is None or not frame.winfo_exists():
            return
        for child in frame.winfo_children():
            child.destroy()
        if not self.checklist_var.get():
            return
        for key, label in self._checklist_type_choices():
            variable = tk.BooleanVar(value=self._checklist_for_type(key))
            tk.Checkbutton(frame, text=label, variable=variable, command=partial(self._save_checklist_type, key, variable)).pack(anchor="w")

    def _checklist_for_type(self, key):
        if not POMODOROS_CONFIG.has_option(CHECKLIST_TYPES_SECTION, key):
            return True
        return POMODOROS_CONFIG.get_boolean_value(CHECKLIST_TYPES_SECTION, key)

    def _save_checklist_type(self, key, variable):
        POMODOROS_CONFIG.set_value(CHECKLIST_TYPES_SECTION, key, str(variable.get()))

    def _checklist_type_key(self, mode):
        if isinstance(mode, CustomMode):
            return mode.text
        if mode == Mode.POMODORO:
            return "pomodoro"
        if mode == Mode.IP:
            return "ip"
        if mode == Mode.RAINBOW:
            return "rainbow"
        if mode == Mode.TEN:
            return "ten"
        return None

    def _move_checklist_type(self, old, new):
        if not POMODOROS_CONFIG.has_option(CHECKLIST_TYPES_SECTION, old):
            return
        POMODOROS_CONFIG.set_value(CHECKLIST_TYPES_SECTION, new, POMODOROS_CONFIG.get_value(CHECKLIST_TYPES_SECTION, old))
        POMODOROS_CONFIG.delete_option(CHECKLIST_TYPES_SECTION, old)

    def _checklist_items(self):
        if not POMODOROS_CONFIG.has_section(CHECKLIST_SECTION):
            self._save_checklist_items(DEFAULT_CHECKLIST)
        items = []
        for _option, value in POMODOROS_CONFIG.iterate_key_values(CHECKLIST_SECTION):
            text = str(value).strip() if value else ""
            if text:
                items.append(text)
        return items

    def _save_checklist_items(self, items):
        if not POMODOROS_CONFIG.has_section(CHECKLIST_SECTION):
            POMODOROS_CONFIG.set_value(CHECKLIST_SECTION, "1", "")
        POMODOROS_CONFIG.clean_section(CHECKLIST_SECTION)
        for index, text in enumerate(items, start=1):
            POMODOROS_CONFIG.set_value(CHECKLIST_SECTION, str(index), text)

    def _open_checklist_editor(self):
        window = getattr(self, "_checklist_editor", None)
        if window is not None and window.winfo_exists():
            window.lift()
            window.focus_force()
            return
        window = tk.Toplevel(self.root)
        window.title("Checklist")
        window.attributes("-topmost", True)
        window.transient(self.root)
        self._checklist_editor = window
        add_row = tk.Frame(window)
        add_row.pack(fill=tk.X, padx=12, pady=(12, 6))
        self._checklist_new_item = tk.StringVar()
        entry = tk.Entry(add_row, textvariable=self._checklist_new_item, width=42)
        entry.pack(side=tk.LEFT)
        entry.bind("<Return>", lambda event: self._add_checklist_item())
        tk.Button(add_row, text="Add", command=self._add_checklist_item).pack(side=tk.LEFT, padx=(6, 0))
        self._checklist_editor_body = tk.Frame(window)
        self._checklist_editor_body.pack(fill=tk.X, padx=12, pady=(0, 12))
        self._rebuild_checklist_editor()
        window.protocol("WM_DELETE_WINDOW", window.destroy)

    def _rebuild_checklist_editor(self):
        body = self._checklist_editor_body
        for child in body.winfo_children():
            child.destroy()
        items = self._checklist_items()
        last = len(items) - 1
        for index, text in enumerate(items):
            row = tk.Frame(body)
            row.pack(anchor="w", pady=1)
            up = tk.Button(row, text="↑", width=2, command=partial(self._move_checklist_item, index, -1))
            up.pack(side=tk.LEFT)
            if index == 0:
                up.config(state=tk.DISABLED)
            down = tk.Button(row, text="↓", width=2, command=partial(self._move_checklist_item, index, 1))
            down.pack(side=tk.LEFT)
            if index == last:
                down.config(state=tk.DISABLED)
            tk.Button(row, text="×", width=2, command=partial(self._remove_checklist_item, index)).pack(side=tk.LEFT, padx=(2, 6))
            tk.Label(row, text=text, anchor="w").pack(side=tk.LEFT)

    def _add_checklist_item(self):
        text = self._checklist_new_item.get().strip()
        if not text:
            return
        items = self._checklist_items()
        items.append(text)
        self._save_checklist_items(items)
        self._checklist_new_item.set("")
        self._rebuild_checklist_editor()

    def _remove_checklist_item(self, index):
        items = self._checklist_items()
        del items[index]
        self._save_checklist_items(items)
        self._rebuild_checklist_editor()

    def _move_checklist_item(self, index, delta):
        items = self._checklist_items()
        target = index + delta
        if target < 0 or target >= len(items):
            return
        items[index], items[target] = items[target], items[index]
        self._save_checklist_items(items)
        self._rebuild_checklist_editor()

    def _show_checklist(self, origin):
        self._close_checklist()
        if not self._checklist_enabled():
            return
        items = self._checklist_items()
        if not items:
            return
        window = tk.Toplevel(self.root)
        window.title("Checklist")
        window.attributes("-topmost", True)
        self._checklist_vars = []
        for item in items:
            variable = tk.BooleanVar(value=False)
            self._checklist_vars.append(variable)
            tk.Checkbutton(window, text=item, variable=variable, anchor="w", justify="left", wraplength=420, command=self._close_checklist_if_done).pack(anchor="w", padx=12, pady=2)
        window.update_idletasks()
        x, y = origin
        xs = f"+{x}" if x >= 0 else str(x)
        ys = f"+{y}" if y >= 0 else str(y)
        window.geometry(f"{max(window.winfo_reqwidth(), 1)}x{max(window.winfo_reqheight(), 1)}{xs}{ys}")
        self._checklist_window = window
        window.deiconify()
        window.lift()

    def _close_checklist_if_done(self):
        if all(variable.get() for variable in self._checklist_vars):
            self._close_checklist()

    def _close_checklist(self):
        window = getattr(self, "_checklist_window", None)
        if window is not None and window.winfo_exists():
            window.destroy()
        self._checklist_window = None
        self._checklist_vars = []

    def _goal(self, key, default):
        if not POMODOROS_CONFIG.has_option(GOALS_SECTION, key):
            return default
        return POMODOROS_CONFIG.get_int_value(GOALS_SECTION, key, default)

    def _format_count(self, emoji, count, goal):
        if goal <= 0:
            return f"{emoji}: {count}"
        return f"{emoji}: {count}/{goal}"

    def _pack_goal_settings(self, window):
        tk.Label(window, text="Daily", font=BOLD_FONT_12).pack(anchor="w", padx=12, pady=(8, 2))
        self._goal_rows = []
        _name, pomodoro_emoji = self._builtin_label("pomodoro")
        self._pack_goal_row(window, "pomodoro", pomodoro_emoji, self._goal("pomodoro", 6), "builtin")
        for key, _icon, _mode, _command, default in self._builtin_pomodoros():
            if self._is_hidden(key):
                continue
            shown = 0 if default is None else self._goal(key, default)
            _builtin_name, builtin_emoji = self._builtin_label(key)
            self._pack_goal_row(window, key, builtin_emoji, shown, "builtin")
        for name, goal, _minutes, emoji in self._custom_types():
            self._pack_goal_row(window, name, f"{emoji} {name}", goal, "custom")

    def _pack_goal_row(self, window, key, label, value, kind):
        variable = tk.StringVar(value=str(value))
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=(2, 2))
        tk.Label(row, text=label, width=18, anchor="w").pack(side=tk.LEFT)
        spinbox = tk.Spinbox(row, from_=0, to=99, width=5, textvariable=variable)
        spinbox.pack(side=tk.LEFT)
        save = partial(self._save_goal, key, variable, kind)
        spinbox.config(command=save)
        spinbox.bind("<FocusOut>", lambda event: save())
        spinbox.bind("<Return>", lambda event: save())
        self._goal_rows.append((key, variable, kind))

    def _custom_record(self, name):
        for type_name, goal, minutes, emoji in self._custom_types():
            if type_name == name:
                return goal, minutes, emoji
        return None

    def _save_goal(self, key, variable, kind):
        text = variable.get().strip()
        if not text.isdigit():
            return
        value = int(text)
        if kind == "custom":
            record = self._custom_record(key)
            if record is None or value == record[0]:
                return
            _goal, minutes, emoji = record
            POMODOROS_CONFIG.set_value(TYPES_SECTION, key, f"{value},{minutes},{emoji}")
        else:
            default = 6 if key == "pomodoro" else 0
            for builtin_key, _icon, _mode, _command, builtin_default in self._builtin_pomodoros():
                if builtin_key == key:
                    default = 0 if builtin_default is None else builtin_default
            if value == self._goal(key, default):
                return
            POMODOROS_CONFIG.set_value(GOALS_SECTION, key, value)
        self._update_count_display()

    def _save_open_goals(self):
        for key, variable, kind in getattr(self, "_goal_rows", ()):
            self._save_goal(key, variable, kind)

    def _pack_background_setting(self, window):
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=(2, 2))
        tk.Label(row, text="Background", width=16, anchor="w").pack(side=tk.LEFT)
        self._background_name = tk.Label(row, text=self._background_caption(), anchor="w")
        self._background_name.pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(row, text="Choose", command=self._choose_background).pack(side=tk.LEFT)
        tk.Button(row, text="Clear", command=self._clear_background).pack(side=tk.LEFT, padx=(4, 0))

    def _background_caption(self):
        stored = POMODOROS_CONFIG.get_value(APPEARANCE_SECTION, "background_name")
        if stored:
            return stored
        path = self._background_path()
        if path:
            return os.path.basename(path)
        return "None"

    def _background_path(self):
        stored = POMODOROS_CONFIG.get_value(APPEARANCE_SECTION, "background")
        if stored and os.path.isfile(stored):
            return stored
        return None

    def _choose_background(self):
        self.root.attributes("-topmost", False)
        self._settings_window.attributes("-topmost", False)
        try:
            path = filedialog.askopenfilename(
                parent=self._settings_window,
                title="Choose a background image",
                filetypes=[("Images", "*.png *.gif *.jpg *.jpeg *.bmp *.webp")],
            )
            if not path:
                return
            try:
                with Image.open(path) as opened:
                    image = ImageOps.exif_transpose(opened)
                    if image.mode != "RGBA":
                        image = image.convert("RGBA")
                    image.save(BACKGROUND_IMAGE, "PNG")
            except OSError:
                messagebox.showerror("Background", "Choose an image file.", parent=self._settings_window)
                return
            POMODOROS_CONFIG.set_value(APPEARANCE_SECTION, "background", BACKGROUND_IMAGE)
            POMODOROS_CONFIG.set_value(APPEARANCE_SECTION, "background_name", os.path.basename(path))
            self._background_name.config(text=os.path.basename(path))
            self._apply_background()
        finally:
            self.root.attributes("-topmost", True)
            if self._settings_window.winfo_exists():
                self._settings_window.attributes("-topmost", True)
                self._settings_window.lift()

    def _clear_background(self):
        if POMODOROS_CONFIG.has_option(APPEARANCE_SECTION, "background"):
            POMODOROS_CONFIG.delete_option(APPEARANCE_SECTION, "background")
        if POMODOROS_CONFIG.has_option(APPEARANCE_SECTION, "background_name"):
            POMODOROS_CONFIG.delete_option(APPEARANCE_SECTION, "background_name")
        if os.path.isfile(BACKGROUND_IMAGE):
            try:
                os.remove(BACKGROUND_IMAGE)
            except OSError:
                pass
        self._background_name.config(text="None")
        self._apply_background()

    def _apply_background(self):
        frame = self.root._scroll_frame
        canvas = self.root._scroll_canvas
        path = self._background_path()
        if not path:
            label = getattr(self, "_background_label", None)
            if label is not None and label.winfo_exists():
                label.destroy()
            self._background_label = None
            self._background_photo = None
            self._background_size = None
            canvas.delete("bg")
            self._clear_frame_covers(self.frame)
            self._paint_frame_backgrounds(frame, BG_COLOR)
            return
        if self.root.state() == "iconic":
            return
        self.root.update_idletasks()
        width = self.frame.winfo_width()
        height = self.frame.winfo_height()
        if width < 2 or height < 2:
            width = max(self.root.winfo_width(), canvas.winfo_width(), 1)
            height = max(self.root.winfo_height(), canvas.winfo_height(), 1)
        if width < 2 or height < 2:
            if not getattr(self, "_background_wait", False):
                self._background_wait = True
                self.root.after_idle(self._apply_background_when_ready)
            return
        signature = (path, os.path.getmtime(path), width, height)
        if getattr(self, "_background_size", None) != signature:
            with Image.open(path) as opened:
                image = ImageOps.exif_transpose(opened).convert("RGBA")
                image = self._fit_image(image, width, height)
                image = self._on_app_background(image)
            self._background_photo = ImageTk.PhotoImage(image)
            self._background_size = signature
        label = getattr(self, "_background_label", None)
        if label is None or not label.winfo_exists():
            label = tk.Label(self.frame, bd=0, highlightthickness=0, bg=BG_COLOR)
            label._ignore_scroll_size = True
            label.place(x=0, y=0, relwidth=1, relheight=1)
            self._background_label = label
        label.configure(image=self._background_photo)
        label.lower()
        canvas.delete("bg")
        canvas.create_image(0, 0, image=self._background_photo, anchor="nw", tags=("bg",))
        canvas.tag_lower("bg")
        frame.configure(bg="")
        self.frame.configure(bg="")
        self._paint_frame_backgrounds(self.frame, "")
        self._sync_frame_covers(self.frame)

    def _apply_background_when_ready(self):
        self._background_wait = False
        self._apply_background()

    def _on_background_configure(self, event):
        if event.widget is not self.root or getattr(self, "_background_fitting", False):
            return
        if self.root.state() == "iconic":
            return
        size = (event.width, event.height)
        if size == getattr(self, "_background_event_size", None):
            return
        self._background_event_size = size
        if not self._background_path():
            return
        self._background_fitting = True
        self._apply_background()
        self._background_fitting = False

    def _on_app_background(self, image):
        text = BG_COLOR.lstrip("#")
        color = tuple(int(text[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
        base = Image.new("RGBA", image.size, color)
        return Image.alpha_composite(base, image.convert("RGBA")).convert("RGB")

    def _fit_image(self, image, width, height):
        return image.resize((width, height), Image.LANCZOS)

    def _paint_frame_backgrounds(self, widget, color):
        for child in widget.winfo_children():
            if child is getattr(self, "_background_label", None):
                continue
            if isinstance(child, tk.Frame):
                child.configure(bg=color)
                self._paint_frame_backgrounds(child, color)

    def _sync_frame_covers(self, widget):
        for child in tuple(widget.winfo_children()):
            if not isinstance(child, tk.Frame):
                continue
            self._cover_frame(child)
            self._sync_frame_covers(child)

    def _cover_frame(self, frame):
        label = getattr(frame, "_bg_cover", None)
        if label is None or not label.winfo_exists():
            label = tk.Label(frame, bd=0, highlightthickness=0, bg=BG_COLOR)
            label._ignore_scroll_size = True
            label._bg_cover = True
            frame._bg_cover = label
        label.configure(image=self._background_photo)
        x = frame.winfo_rootx() - self.frame.winfo_rootx()
        y = frame.winfo_rooty() - self.frame.winfo_rooty()
        label.place(x=-x, y=-y)
        label.lower()

    def _clear_frame_covers(self, widget):
        for child in tuple(widget.winfo_children()):
            if not isinstance(child, tk.Frame):
                continue
            label = getattr(child, "_bg_cover", None)
            if label is not None and label.winfo_exists():
                label.destroy()
            child._bg_cover = None
            self._clear_frame_covers(child)

    def _pack_sound_setting(self, window, label, option):
        row = tk.Frame(window)
        row.pack(anchor="w", padx=12, pady=(2, 2))
        tk.Label(row, text=label, width=16, anchor="w").pack(side=tk.LEFT)
        name = tk.Label(row, text=os.path.basename(self._sound_path(option)), anchor="w")
        name.pack(side=tk.LEFT, padx=(0, 8))
        self._sound_labels[option] = name
        tk.Button(row, text="Choose", command=partial(self._choose_sound, option)).pack(side=tk.LEFT)
        tk.Button(row, text="▶", command=partial(self._play_sound, option), font=("Segoe UI Emoji", 10)).pack(side=tk.LEFT, padx=(4, 0))

    def _sound_path(self, option):
        stored = POMODOROS_CONFIG.get_value(SOUNDS_SECTION, option)
        if stored and os.path.isfile(stored):
            return stored
        return _TIMER_DONE_MP3

    def _volume(self):
        return max(0, min(100, POMODOROS_CONFIG.get_int_value(SOUNDS_SECTION, "volume", 100)))

    def _save_volume(self, _value=None):
        value = max(0, min(100, int(self.volume_var.get())))
        if value == self._volume():
            return
        POMODOROS_CONFIG.set_value(SOUNDS_SECTION, "volume", value)

    def _choose_sound(self, option):
        self.root.attributes("-topmost", False)
        self._settings_window.attributes("-topmost", False)
        try:
            path = filedialog.askopenfilename(
                parent=self._settings_window,
                title="Choose an mp3",
                filetypes=[("MP3", "*.mp3")],
            )
            if not path:
                return
            if not path.lower().endswith(".mp3") or not os.path.isfile(path):
                messagebox.showerror("Sound", "Choose an mp3 file.", parent=self._settings_window)
                return
            os.makedirs(SOUNDS_DIR, exist_ok=True)
            dest = os.path.join(SOUNDS_DIR, option + ".mp3")
            _stop_timer_done_sound()
            if os.path.abspath(path) != os.path.abspath(dest):
                shutil.copyfile(path, dest)
            POMODOROS_CONFIG.set_value(SOUNDS_SECTION, option, dest)
            self._sound_labels[option].config(text=os.path.basename(dest))
            self._play_sound(option)
        finally:
            self.root.attributes("-topmost", True)
            if self._settings_window.winfo_exists():
                self._settings_window.attributes("-topmost", True)
                self._settings_window.lift()

    def _close_settings(self):
        self._save_pomodoro_minutes()
        self._save_break_minutes()
        self._save_cycle_size()
        self._save_open_goals()
        self._settings_window.destroy()

    def _place_gear(self, holder, command):
        gear = tk.Button(
            holder,
            text="⚙️",
            command=command,
            font=("Segoe UI Emoji", 8),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        gear.place(relx=0.0, rely=1.0, anchor="sw", width=16, height=16)
        gear.lift()

    def _pack_counted_button(self, parent, icon_path, command, emoji, remove_command=None, edit_command=None, tooltip=None, before=None):
        holder = tk.Frame(parent)
        button = add_image_button(holder, icon_path, command)
        button.pack()
        if tooltip:
            add_tooltip(button, tooltip)
        if remove_command:
            remove = tk.Button(
                holder,
                text="×",
                command=remove_command,
                font=("Segoe UI", 7, "bold"),
                padx=0,
                pady=0,
                bd=1,
                highlightthickness=0,
            )
            remove.place(relx=1.0, rely=0.0, anchor="ne", width=16, height=16)
            remove.lift()
        self._place_gear(holder, edit_command)
        plus = tk.Button(
            holder,
            text="+",
            command=partial(self._add, emoji),
            font=("Segoe UI", 7, "bold"),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        plus.place(relx=1.0, rely=1.0, anchor="se", width=16, height=16)
        plus.lift()
        if before is None:
            holder.pack(side=tk.LEFT, padx=2)
        else:
            holder.pack(side=tk.LEFT, padx=2, before=before)
        return button

    def _builtin_meta(self, key):
        if key == "pomodoro":
            return "Pomodoro", Mode.POMODORO.emoji, "pomodoro.png", 6
        for builtin_key, icon, mode, _command, default in self._builtin_pomodoros():
            if builtin_key == key:
                names = {"ip": "IP", "rainbow": "Rainbow", "ten": "Ten"}
                goal = 0 if default is None else default
                return names[key], mode.emoji, icon, goal
        return key, Mode.POMODORO.emoji, "pomodoro.png", 0

    def _builtin_label(self, key):
        default_name, default_emoji, _icon, _goal = self._builtin_meta(key)
        stored = POMODOROS_CONFIG.get_value(LABELS_SECTION, key)
        if not stored or "," not in str(stored):
            return default_name, default_emoji
        name, emoji = str(stored).split(",", 1)
        return name or default_name, emoji or default_emoji

    def _refresh_taskbar_icon(self, icon_path=None):
        if not icon_path:
            icon_path = IDLE_ICON
        add_icon(self.root, icon_path)
        _use_taskbar_icon(self.root, icon_path)

    def _session_icon(self, mode, task_name=None):
        if task_name:
            path = os.path.join(ONGOING_ICONS_DIR, task_name + ".png")
            if os.path.isfile(path):
                return path
        if isinstance(mode, CustomMode):
            path = os.path.join(TYPE_ICONS_DIR, mode.text + ".png")
            if os.path.isfile(path):
                return path
        if mode == Mode.IP:
            return self._builtin_icon("ip")
        if mode == Mode.RAINBOW:
            return self._builtin_icon("rainbow")
        if mode == Mode.TEN:
            return self._builtin_icon("ten")
        if mode == Mode.BREAK:
            return ICONS_DIR + "break.png"
        return self._builtin_icon("pomodoro")

    def _show_session_icon(self, mode, task_name=None):
        self._refresh_taskbar_icon(self._session_icon(mode, task_name))

    def _builtin_icon(self, key):
        _name, _emoji, filename, _goal = self._builtin_meta(key)
        override = os.path.join(ICON_OVERRIDES_DIR, key + ".png")
        if os.path.isfile(override):
            return override
        return ICONS_DIR + filename

    def _pack_pomodoro_button(self):
        if self._pomodoro_holder is not None:
            self._pomodoro_holder.destroy()
        name, _emoji = self._builtin_label("pomodoro")
        button = self._pack_counted_button(
            self.types_row,
            self._builtin_icon("pomodoro"),
            self.start_work,
            Mode.POMODORO.emoji,
            edit_command=partial(self._edit_builtin, "pomodoro"),
            tooltip=name,
            before=self.movable_types_frame,
        )
        self._pomodoro_holder = button.master

    def _builtin_pomodoros(self):
        return (
            ("ip", "ip.png", Mode.IP, partial(self.start_work, None, Mode.IP), 2),
            ("rainbow", "theme.png", Mode.RAINBOW, partial(self.start_work, None, Mode.RAINBOW), 1),
            ("ten", "ten.png", Mode.TEN, self.start_10, None),
        )

    def _is_hidden(self, key):
        return POMODOROS_CONFIG.has_option(HIDDEN_SECTION, key)

    def _update_builtin_types(self):
        self._update_top_icons()
        self._rebuild_checklist_type_settings()

    def _update_custom_types(self):
        self._update_top_icons()
        self._rebuild_checklist_type_settings()

    def _order_list(self, option, default_ids):
        stored = POMODOROS_CONFIG.get_value(ORDER_SECTION, option)
        saved = str(stored).split("|") if stored else []
        known = set(default_ids)
        ordered = [item for item in saved if item in known]
        seen = set(ordered)
        for item in default_ids:
            if item not in seen:
                ordered.append(item)
        return ordered

    def _top_entries(self):
        catalog = {}
        default_ids = []
        for key, _icon, _mode, _command, _default in self._builtin_pomodoros():
            if self._is_hidden(key):
                continue
            ident = "builtin:" + key
            catalog[ident] = ("builtin", key)
            default_ids.append(ident)
        for name, _goal, _minutes, _emoji in self._custom_types():
            ident = "custom:" + name
            catalog[ident] = ("custom", name)
            default_ids.append(ident)
        return [(catalog[ident], ident) for ident in self._order_list("top", default_ids)]

    def _visible_top_entries(self):
        visible = []
        for entry, ident in self._top_entries():
            kind, key = entry
            if kind == "custom" and not os.path.isfile(os.path.join(TYPE_ICONS_DIR, key + ".png")):
                continue
            visible.append((entry, ident))
        return visible

    def _bottom_entries(self):
        counts = {}
        default_ids = []
        for name, count in POMODOROS_CONFIG.iterate_key_values(ONGOING_SECTION):
            counts[name] = count
            default_ids.append(name)
        return [(name, counts[name]) for name in self._order_list("bottom", default_ids)]

    def _rename_order_id(self, option, old_id, new_id):
        stored = POMODOROS_CONFIG.get_value(ORDER_SECTION, option)
        if not stored or old_id == new_id:
            return
        parts = [new_id if part == old_id else part for part in str(stored).split("|")]
        POMODOROS_CONFIG.set_value(ORDER_SECTION, option, "|".join(parts))

    def _is_reordering(self, kind):
        return self._reorder_top if kind == "top" else self._reorder_bottom

    def _toggle_reorder(self, kind):
        if kind == "top":
            self._reorder_top = not self._reorder_top
            self._reorder_top_button.config(relief=tk.SUNKEN if self._reorder_top else tk.RAISED)
            self._update_top_icons()
        else:
            self._reorder_bottom = not self._reorder_bottom
            self._reorder_bottom_button.config(relief=tk.SUNKEN if self._reorder_bottom else tk.RAISED)
            self._update_ongoing_tasks()
        self._fit_window()

    def _move_pomodoro(self, kind, index, delta):
        if kind == "top":
            ids = [ident for _entry, ident in self._visible_top_entries()]
        else:
            ids = [name for name, _count in self._bottom_entries()]
        target = index + delta
        if target < 0 or target >= len(ids):
            return
        ids[index], ids[target] = ids[target], ids[index]
        POMODOROS_CONFIG.set_value(ORDER_SECTION, kind, "|".join(ids))
        if kind == "top":
            self._update_top_icons()
            self._update_count_display()
        else:
            self._update_ongoing_tasks()
        self._fit_window()

    def _pack_arrowed(self, parent, kind, index, total, fill):
        if not self._is_reordering(kind):
            fill(parent)
            return
        outer = tk.Frame(parent)
        left = tk.Button(outer, text="‹", width=1, padx=0, pady=0, command=partial(self._move_pomodoro, kind, index, -1))
        left.pack(side=tk.LEFT)
        if index == 0:
            left.config(state=tk.DISABLED)
        fill(outer)
        right = tk.Button(outer, text="›", width=1, padx=0, pady=0, command=partial(self._move_pomodoro, kind, index, 1))
        right.pack(side=tk.LEFT)
        if index == total - 1:
            right.config(state=tk.DISABLED)
        outer.pack(side=tk.LEFT)

    def _pack_builtin_icon(self, key, parent):
        for builtin_key, _icon, mode, command, _default in self._builtin_pomodoros():
            if builtin_key != key:
                continue
            name, _shown = self._builtin_label(key)
            button = self._pack_counted_button(
                parent,
                self._builtin_icon(key),
                command,
                mode.emoji,
                partial(self._hide_builtin, key),
                partial(self._edit_builtin, key),
                name,
            )
            self._builtin_limit_buttons[key] = button
            return

    def _pack_custom_icon(self, name, parent):
        record = self._custom_record(name)
        if record is None:
            return
        _goal, minutes, _emoji = record
        path = os.path.join(TYPE_ICONS_DIR, name + ".png")
        if os.path.isfile(path):
            self._pack_custom_type_button(parent, path, name, minutes)

    def _update_top_icons(self):
        for widget in self.movable_types_frame.winfo_children():
            widget.destroy()
        self._builtin_limit_buttons = {}
        self._custom_limit_buttons = {}
        entries = self._visible_top_entries()
        total = len(entries)
        for index, ((kind, key), _ident) in enumerate(entries):
            if kind == "builtin":
                self._pack_arrowed(self.movable_types_frame, "top", index, total, partial(self._pack_builtin_icon, key))
            else:
                self._pack_arrowed(self.movable_types_frame, "top", index, total, partial(self._pack_custom_icon, key))
        self._fit_window()

    def _hide_builtin(self, key):
        POMODOROS_CONFIG.set_value(HIDDEN_SECTION, key, "1")
        self._update_builtin_types()
        self._update_count_display()

    def start_work(self, task_name=None, mode=Mode.POMODORO):
        if task_name:
            self.current_ongoing_task = task_name
            self.engine.set_action(task_name)
            self.root.title(f"{task_name} | {TITLE}")
        else:
            self.current_ongoing_task = None
            self.engine.set_action("")
            self.root.title(TITLE)
        self._show_session_icon(mode, task_name)
        self._restart_work = partial(self.start_work, task_name, mode)
        self._reset_finished_cycle()
        self._remember_cycle_type(mode)
        minutes = self._pomodoro_minutes() if mode == Mode.POMODORO else None
        self.engine.start(mode, minutes)

    def start_10(self):
        self._show_session_icon(Mode.TEN)
        self._restart_work = self.start_10
        self._reset_finished_cycle()
        self._remember_cycle_type(Mode.TEN)
        self.engine.start(Mode.TEN)

    def start_break(self):
        self._show_session_icon(Mode.BREAK)
        self.engine.set_action("")
        self.engine.start(Mode.BREAK, self._break_minutes())

    def _engine_started(self, mode: Mode, total_seconds: int):
        self.session_total_seconds = total_seconds
        self._sync_taskbar_progress(total_seconds, mode)
        self._notify(self._start_handlers, mode)
        self._update_pause_button()
        self._update_count_display()
        origin = (self.root.winfo_rootx(), self.root.winfo_rooty())
        self._dismiss_panel(minimize_only=True)
        type_key = self._checklist_type_key(mode)
        if mode.is_work() and type_key is not None and self._checklist_for_type(type_key):
            self._show_checklist(origin)
        else:
            self._close_checklist()

    def _engine_tick(self, mode: Mode, remaining_seconds: int):
        mins, secs = divmod(max(0, remaining_seconds), 60)
        prefix = "⏸ " if self.engine.is_paused else ""
        self.countdown_var.set(f"{prefix}{mode.text}: {mins:02d}:{secs:02d}")
        self._sync_taskbar_progress(remaining_seconds, mode)

    def _engine_completed(self, mode: Mode):
        self._sync_taskbar_progress(0, mode)
        self._play_timer_up_sound(mode)
        self.frame.configure(bg="" if self._background_path() else "SystemButtonFace")
        self.countdown_var.set(f"{mode.text}: 00:00")
        if mode == Mode.POMODORO:
            self.after_pomodoro_timer()
        if mode.is_work():
            POMODOROS_CONFIG.inc(mode.emoji)
        if self.auto_cycle_var.get() and self._start_next_step(mode):
            return
        self._engine_stopped()

    def _start_next_step(self, mode):
        if mode.is_work():
            if not self._same_cycle_type(mode):
                return False
            self._cycle_done += 1
            if self._cycle_done >= self._cycle_size():
                return False
            self._quiet_finish()
            self.start_break()
            return True
        if self._restart_work is None:
            return False
        self._quiet_finish()
        self._restart_work()
        return True

    def _pomodoro_type(self, mode):
        if isinstance(mode, CustomMode):
            return mode.text
        return mode

    def _remember_cycle_type(self, mode):
        if self._cycle_type is None:
            self._cycle_type = self._pomodoro_type(mode)

    def _same_cycle_type(self, mode):
        if self._cycle_type is None:
            self._cycle_type = self._pomodoro_type(mode)
        return self._pomodoro_type(mode) == self._cycle_type

    def _reset_finished_cycle(self):
        if self._cycle_done >= self._cycle_size():
            self._cycle_done = 0
            self._cycle_type = None

    def _quiet_finish(self):
        self._notify(self._stop_handlers)
        self._update_pause_button()
        POMODOROS_CONFIG.refresh()
        self._update_count_display()

    def _engine_stopped(self):
        self._notify(self._stop_handlers)
        self._update_pause_button()
        self._show_panel()
        self._refresh_data()
        self._fit_window()
        self.countdown_var.set("Idle")
        self._refresh_taskbar_icon()
        _set_taskbar_progress(self.root, 0, 0, 0)
        self._close_checklist()

    def after_pomodoro_timer(self):
        if self.current_ongoing_task:
            POMODOROS_CONFIG.increase_value(ONGOING_SECTION, self.current_ongoing_task)
            self.current_ongoing_task = None

    def _show_panel(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def _fit_window(self):
        resize_to_content(self.root)
        self._apply_background()

    def _dismiss_panel(self, minimize_only=False):
        if minimize_only:
            self.root.iconify()
        else:
            self._on_close()

    def _refresh_data(self):
        POMODOROS_CONFIG.refresh()
        self._update_top_icons()
        self._update_count_display()
        self._update_ongoing_tasks()

    def _add(self, emoji):
        POMODOROS_CONFIG.inc(emoji)
        self._update_count_display()

    def _toggle_pause(self):
        if self.engine.is_paused:
            self.engine.resume()
            self._notify(self._resume_handlers)
        elif self.engine.is_running:
            self.engine.pause()
            self._notify(self._pause_handlers)
        self._update_pause_button()

    def _update_pause_button(self):
        self.pause_button.config(state=tk.NORMAL, text="▶" if self.engine.is_paused else "⏸")

    def _ongoing_icons(self):
        return {get_filename_no_extension(path): path for path in get_images(ONGOING_ICONS_DIR)}

    def _update_ongoing_tasks(self):
        for frame in (self.ongoing_icons_frame, self.ongoing_frame):
            for widget in frame.winfo_children():
                widget.destroy()
        icons = self._ongoing_icons()
        show_counters = self.show_ongoing_var.get()
        entries = self._bottom_entries()
        total = len(entries)
        if show_counters:
            tk.Label(self.ongoing_frame, text="Ongoing:", font=BOLD_FONT_12).pack(pady=(12, 6))
        for index, (name, count) in enumerate(entries):
            cmd = partial(self.start_work, name)
            icon_path = icons.get(name)
            if icon_path:
                self._pack_arrowed(self.ongoing_icons_frame, "bottom", index, total, partial(self._pack_ongoing_button, icon_path, name, cmd))
            if show_counters:
                tk.Button(self.ongoing_frame, text=f"{name} ({count})", command=cmd).pack()
        self.ongoing_icons_frame.pack(before=self.counters_frame)
        if show_counters:
            self.ongoing_frame.pack(after=self.counters_frame)
        else:
            self.ongoing_frame.pack_forget()
        self._fit_window()

    def _pack_ongoing_button(self, path, name, command, parent):
        holder = tk.Frame(parent)
        button = tk.Button(holder)
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
            if image.size != ICON_SIZE:
                image = image.resize(ICON_SIZE, Image.LANCZOS)
        button.image = ImageTk.PhotoImage(image)
        button.config(image=button.image, command=command)
        add_tooltip(button, name)
        button.pack()
        remove = tk.Button(
            holder,
            text="×",
            command=partial(self._remove_ongoing, name, path),
            font=("Segoe UI", 7, "bold"),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        remove.place(relx=1.0, rely=0.0, anchor="ne", width=16, height=16)
        remove.lift()
        plus = tk.Button(
            holder,
            text="+",
            command=partial(self._increment_ongoing, name),
            font=("Segoe UI", 7, "bold"),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        plus.place(relx=1.0, rely=1.0, anchor="se", width=16, height=16)
        plus.lift()
        self._place_gear(holder, partial(self._edit_ongoing, name))
        holder.pack(side=tk.LEFT, padx=2)

    def _open_add_panel(self):
        window = getattr(self, "_add_window", None)
        if window is not None and window.winfo_exists():
            window.lift()
            window.focus_force()
            return
        window = tk.Toplevel(self.root)
        window.title("Add")
        window.attributes("-topmost", True)
        window.resizable(False, False)
        window.transient(self.root)
        self._add_window = window
        self._top_image_path = None
        self._bottom_image_path = None

        top = tk.LabelFrame(window, text="Top pomodoro", padx=8, pady=8)
        top.pack(fill=tk.X, padx=12, pady=(12, 6))
        self._top_image_label = tk.StringVar(value="No image")
        self._add_image_row(top, "top", self._top_image_label)
        self._top_name_var = tk.StringVar()
        self._add_entry_row(top, "Name", self._top_name_var)
        self._top_emoji_var = tk.StringVar(value="🍅")
        self._add_entry_row(top, "Emoji", self._top_emoji_var)
        self._top_minutes_var = tk.StringVar(value="25")
        self._add_minutes_row(top, self._top_minutes_var)
        self._top_goal_var = tk.StringVar(value="1")
        self._add_goal_row(top, self._top_goal_var)
        tk.Button(top, text="Add", command=self._submit_top_pomodoro).pack(anchor="e", pady=(6, 0))

        bottom = tk.LabelFrame(window, text="Bottom pomodoro", padx=8, pady=8)
        bottom.pack(fill=tk.X, padx=12, pady=(6, 12))
        self._bottom_image_label = tk.StringVar(value="No image")
        self._add_image_row(bottom, "bottom", self._bottom_image_label)
        self._bottom_name_var = tk.StringVar()
        self._add_entry_row(bottom, "Name", self._bottom_name_var)
        tk.Button(bottom, text="Add", command=self._submit_bottom_pomodoro).pack(anchor="e", pady=(6, 0))

        window.update_idletasks()
        window.geometry(f"+{self.root.winfo_rootx()}+{self.root.winfo_rooty() + self.root.winfo_height()}")

    def _add_image_row(self, parent, which, label_var):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text="Icon", width=10, anchor="w").pack(side=tk.LEFT)
        tk.Button(row, text="Upload", command=partial(self._pick_add_image, which)).pack(side=tk.LEFT)
        tk.Label(row, textvariable=label_var, anchor="w").pack(side=tk.LEFT, padx=(8, 0))

    def _add_entry_row(self, parent, label, variable):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text=label, width=10, anchor="w").pack(side=tk.LEFT)
        tk.Entry(row, textvariable=variable, width=22).pack(side=tk.LEFT)

    def _add_minutes_row(self, parent, variable):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text="Minutes", width=10, anchor="w").pack(side=tk.LEFT)
        tk.Spinbox(row, from_=1, to=240, width=6, textvariable=variable).pack(side=tk.LEFT)

    def _add_goal_row(self, parent, variable):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text="Daily", width=10, anchor="w").pack(side=tk.LEFT)
        tk.Spinbox(row, from_=1, to=99, width=6, textvariable=variable).pack(side=tk.LEFT)

    def _pick_add_image(self, which):
        window = self._edit_window if which == "edit" else self._add_window
        self.root.attributes("-topmost", False)
        window.attributes("-topmost", False)
        try:
            path = filedialog.askopenfilename(
                parent=window,
                title="Choose a square image",
                filetypes=[("Images", "*.png *.gif *.jpg *.jpeg *.bmp")],
            )
            if not path:
                return
            if self._load_square_image(path, window) is None:
                return
            if which == "top":
                self._top_image_path = path
                self._top_image_label.set(os.path.basename(path))
            elif which == "edit":
                self._edit_image_path = path
                self._edit_image_label.set(os.path.basename(path))
            else:
                self._bottom_image_path = path
                self._bottom_image_label.set(os.path.basename(path))
        finally:
            self.root.attributes("-topmost", True)
            if window.winfo_exists():
                window.attributes("-topmost", True)
                window.lift()

    def _load_square_image(self, path, parent):
        try:
            opened = Image.open(path)
        except OSError:
            messagebox.showerror("Image", "Could not open that image.", parent=parent)
            return None
        with opened:
            image = ImageOps.exif_transpose(opened)
            if image.width != image.height:
                messagebox.showerror("Square image", "Choose a square image.", parent=parent)
                return None
            return image.convert("RGBA")

    def _clean_name(self, text, banned):
        name = text.strip().rstrip(".")
        if not name or any(ch in name for ch in banned):
            return None
        return name

    def _submit_top_pomodoro(self):
        parent = self._add_window
        if not self._top_image_path:
            messagebox.showerror("Image", "Choose a square image.", parent=parent)
            return
        name = self._clean_name(self._top_name_var.get(), '<>:"/\\|?*=,')
        if name is None:
            messagebox.showerror("Name", "Enter a valid name.", parent=parent)
            return
        emoji = self._top_emoji_var.get().strip() or "🍅"
        if "," in emoji:
            messagebox.showerror("Emoji", "Enter an emoji without a comma.", parent=parent)
            return
        minutes_text = self._top_minutes_var.get().strip()
        if not minutes_text.isdigit() or int(minutes_text) < 1:
            messagebox.showerror("Minutes", "Enter the time in minutes.", parent=parent)
            return
        minutes = int(minutes_text)
        goal_text = self._top_goal_var.get().strip()
        if not goal_text.isdigit() or int(goal_text) < 1:
            messagebox.showerror("Daily", "Enter the daily count.", parent=parent)
            return
        goal = int(goal_text)
        image = self._load_square_image(self._top_image_path, parent)
        if image is None:
            return
        os.makedirs(TYPE_ICONS_DIR, exist_ok=True)
        dest = os.path.join(TYPE_ICONS_DIR, name + ".png")
        if os.path.exists(dest) or POMODOROS_CONFIG.has_option(TYPES_SECTION, name) or POMODOROS_CONFIG.has_option(NUMBERS, name):
            messagebox.showerror("Name", "That name is already used.", parent=parent)
            return
        image.resize(ICON_SIZE, Image.LANCZOS).save(dest)
        POMODOROS_CONFIG.set_value(TYPES_SECTION, name, f"{goal},{minutes},{emoji}")
        POMODOROS_CONFIG.set_num(name, 0)
        self._top_image_path = None
        self._top_image_label.set("No image")
        self._top_name_var.set("")
        self._top_emoji_var.set("🍅")
        self._top_minutes_var.set("25")
        self._top_goal_var.set("1")
        self._update_custom_types()
        self._update_count_display()

    def _submit_bottom_pomodoro(self):
        parent = self._add_window
        if not self._bottom_image_path:
            messagebox.showerror("Image", "Choose a square image.", parent=parent)
            return
        name = self._clean_name(self._bottom_name_var.get(), '<>:"/\\|?*=')
        if name is None:
            messagebox.showerror("Name", "Enter a valid name.", parent=parent)
            return
        image = self._load_square_image(self._bottom_image_path, parent)
        if image is None:
            return
        os.makedirs(ONGOING_ICONS_DIR, exist_ok=True)
        dest = os.path.join(ONGOING_ICONS_DIR, name + ".png")
        if os.path.exists(dest) or POMODOROS_CONFIG.has_option(ONGOING_SECTION, name):
            messagebox.showerror("Name", "That name is already used.", parent=parent)
            return
        image.resize(ICON_SIZE, Image.LANCZOS).save(dest)
        POMODOROS_CONFIG.set_value(ONGOING_SECTION, name, 0)
        self._bottom_image_path = None
        self._bottom_image_label.set("No image")
        self._bottom_name_var.set("")
        self._update_ongoing_tasks()

    def _edit_builtin(self, key):
        name, emoji = self._builtin_label(key)
        _default_name, _default_emoji, _icon, default_goal = self._builtin_meta(key)
        self._open_editor("builtin", key, name, emoji, self._goal(key, default_goal), self._builtin_icon(key), 99)

    def _edit_custom(self, name):
        record = self._custom_record(name)
        if record is None:
            return
        goal, _minutes, emoji = record
        self._open_editor("custom", name, name, emoji, goal, os.path.join(TYPE_ICONS_DIR, name + ".png"), 99)

    def _edit_ongoing(self, name):
        count = POMODOROS_CONFIG.get_int_value(ONGOING_SECTION, name, 0)
        self._open_editor("ongoing", name, name, None, count, os.path.join(ONGOING_ICONS_DIR, name + ".png"), 9999)

    def _open_editor(self, kind, key, name, emoji, number, icon_path, maximum):
        window = getattr(self, "_edit_window", None)
        if window is not None and window.winfo_exists():
            window.destroy()
        window = tk.Toplevel(self.root)
        window.title("Edit")
        window.attributes("-topmost", True)
        window.resizable(False, False)
        window.transient(self.root)
        self._edit_window = window
        self._edit_kind = kind
        self._edit_key = key
        self._edit_image_path = None
        self._edit_name_var = tk.StringVar(value=name)
        self._edit_number_var = tk.StringVar(value=str(number))
        self._edit_emoji_var = tk.StringVar(value=emoji or "🍅")
        shown = os.path.basename(icon_path) if icon_path and os.path.isfile(icon_path) else "No image"
        self._edit_image_label = tk.StringVar(value=shown)
        form = tk.Frame(window, padx=12, pady=12)
        form.pack()
        self._add_image_row(form, "edit", self._edit_image_label)
        self._add_entry_row(form, "Name", self._edit_name_var)
        if kind != "ongoing":
            self._add_entry_row(form, "Emoji", self._edit_emoji_var)
        self._add_number_row(form, self._edit_number_var, maximum)
        tk.Button(form, text="Save", command=self._save_editor).pack(anchor="e", pady=(6, 0))
        window.update_idletasks()
        window.geometry(f"+{self.root.winfo_rootx()}+{self.root.winfo_rooty() + self.root.winfo_height()}")

    def _add_number_row(self, parent, variable, maximum):
        row = tk.Frame(parent)
        row.pack(fill=tk.X, pady=2)
        tk.Label(row, text="Number", width=10, anchor="w").pack(side=tk.LEFT)
        tk.Spinbox(row, from_=0, to=maximum, width=6, textvariable=variable).pack(side=tk.LEFT)

    def _read_editor_number(self, maximum):
        text = self._edit_number_var.get().strip()
        if not text.isdigit():
            return None
        value = int(text)
        if value > maximum:
            return None
        return value

    def _save_resized_icon(self, image, dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        image.resize(ICON_SIZE, Image.LANCZOS).save(dest)

    def _store_edited_icon(self, old_path, new_path):
        if self._edit_image_path:
            image = self._load_square_image(self._edit_image_path, self._edit_window)
            if image is None:
                return False
            self._save_resized_icon(image, new_path)
            if os.path.abspath(old_path) != os.path.abspath(new_path) and os.path.isfile(old_path):
                icons_root = os.path.normcase(os.path.abspath(ICONS_DIR))
                old_abs = os.path.normcase(os.path.abspath(old_path))
                if not old_abs.startswith(icons_root):
                    delete_file(old_path)
            return True
        if os.path.abspath(old_path) != os.path.abspath(new_path) and os.path.isfile(old_path):
            os.makedirs(os.path.dirname(new_path), exist_ok=True)
            os.replace(old_path, new_path)
        return True

    def _sync_open_goal(self, key, number):
        for goal_key, variable, _kind in getattr(self, "_goal_rows", ()):
            if goal_key == key:
                variable.set(str(number))

    def _save_editor(self):
        if self._edit_kind == "builtin":
            self._save_builtin_editor()
        elif self._edit_kind == "custom":
            self._save_custom_editor()
        else:
            self._save_ongoing_editor()

    def _editor_name(self, banned):
        name = self._clean_name(self._edit_name_var.get(), banned)
        if name is None:
            messagebox.showerror("Name", "Enter a valid name.", parent=self._edit_window)
        return name

    def _editor_emoji(self, default):
        emoji = self._edit_emoji_var.get().strip() or default
        if "," in emoji:
            messagebox.showerror("Emoji", "Enter an emoji without a comma.", parent=self._edit_window)
            return None
        return emoji

    def _save_builtin_editor(self):
        key = self._edit_key
        default_name, default_emoji, _icon, _goal = self._builtin_meta(key)
        name = self._editor_name(',<>:"/\\|?*=')
        if name is None:
            return
        emoji = self._editor_emoji(default_emoji)
        if emoji is None:
            return
        number = self._read_editor_number(99)
        if number is None:
            messagebox.showerror("Number", "Enter the number of pomodoros.", parent=self._edit_window)
            return
        old_path = self._builtin_icon(key)
        new_path = os.path.join(ICON_OVERRIDES_DIR, key + ".png")
        if self._edit_image_path:
            if not self._store_edited_icon(old_path, new_path):
                return
        POMODOROS_CONFIG.set_value(GOALS_SECTION, key, number)
        if name == default_name and emoji == default_emoji:
            if POMODOROS_CONFIG.has_option(LABELS_SECTION, key):
                POMODOROS_CONFIG.delete_option(LABELS_SECTION, key)
        else:
            POMODOROS_CONFIG.set_value(LABELS_SECTION, key, f"{name},{emoji}")
        if key == "pomodoro":
            self._pack_pomodoro_button()
            if self.engine.is_running or self.engine.is_paused:
                self._show_session_icon(self.engine.mode, self.current_ongoing_task)
            else:
                self._refresh_taskbar_icon()
        self._update_builtin_types()
        self._update_count_display()
        self._sync_open_goal(key, number)
        self._edit_window.destroy()

    def _save_custom_editor(self):
        old = self._edit_key
        record = self._custom_record(old)
        if record is None:
            return
        _goal, minutes, _emoji = record
        name = self._editor_name(',<>:"/\\|?*=')
        if name is None:
            return
        emoji = self._editor_emoji("🍅")
        if emoji is None:
            return
        number = self._read_editor_number(99)
        if number is None:
            messagebox.showerror("Number", "Enter the number of pomodoros.", parent=self._edit_window)
            return
        old_path = os.path.join(TYPE_ICONS_DIR, old + ".png")
        new_path = os.path.join(TYPE_ICONS_DIR, name + ".png")
        if name != old and (os.path.exists(new_path) or POMODOROS_CONFIG.has_option(TYPES_SECTION, name) or POMODOROS_CONFIG.has_option(NUMBERS, name)):
            messagebox.showerror("Name", "That name is already used.", parent=self._edit_window)
            return
        if not self._store_edited_icon(old_path, new_path):
            return
        count = POMODOROS_CONFIG.get_num(old)
        POMODOROS_CONFIG.set_value(TYPES_SECTION, name, f"{number},{minutes},{emoji}")
        if name != old:
            POMODOROS_CONFIG.delete_option(TYPES_SECTION, old)
            POMODOROS_CONFIG.set_num(name, count)
            if POMODOROS_CONFIG.has_option(NUMBERS, old):
                POMODOROS_CONFIG.delete_option(NUMBERS, old)
            self._rename_order_id("top", "custom:" + old, "custom:" + name)
            self._move_checklist_type(old, name)
        self._update_custom_types()
        self._update_count_display()
        self._sync_open_goal(name, number)
        self._edit_window.destroy()

    def _save_ongoing_editor(self):
        old = self._edit_key
        name = self._editor_name('<>:"/\\|?*=')
        if name is None:
            return
        number = self._read_editor_number(9999)
        if number is None:
            messagebox.showerror("Number", "Enter the number of pomodoros.", parent=self._edit_window)
            return
        old_path = os.path.join(ONGOING_ICONS_DIR, old + ".png")
        new_path = os.path.join(ONGOING_ICONS_DIR, name + ".png")
        if name != old and (os.path.exists(new_path) or POMODOROS_CONFIG.has_option(ONGOING_SECTION, name)):
            messagebox.showerror("Name", "That name is already used.", parent=self._edit_window)
            return
        if not self._store_edited_icon(old_path, new_path):
            return
        POMODOROS_CONFIG.set_value(ONGOING_SECTION, name, number)
        if name != old:
            POMODOROS_CONFIG.delete_option(ONGOING_SECTION, old)
            self._rename_order_id("bottom", old, name)
        if self.current_ongoing_task == old:
            self.current_ongoing_task = name
            self.engine.set_action(name)
            self.root.title(f"{name} | {TITLE}")
            self._restart_work = partial(self.start_work, name, Mode.POMODORO)
        self._update_ongoing_tasks()
        self._edit_window.destroy()

    def _increment_ongoing(self, name):
        POMODOROS_CONFIG.increase_value(ONGOING_SECTION, name)
        self._update_ongoing_tasks()
        self._add(Mode.POMODORO.emoji)

    def _remove_ongoing(self, name, path):
        delete_file(path)
        POMODOROS_CONFIG.delete_option(ONGOING_SECTION, name)
        self._update_ongoing_tasks()

    def _custom_types(self):
        if not POMODOROS_CONFIG.has_section(TYPES_SECTION):
            return
        for name, value in POMODOROS_CONFIG.iterate_key_values(TYPES_SECTION):
            pieces = str(value).split(",", 2)
            emoji = pieces[2] if len(pieces) > 2 and pieces[2] else "🍅"
            yield name, int(pieces[0]), int(pieces[1]), emoji

    def _pack_custom_type_button(self, parent, path, name, minutes):
        holder = tk.Frame(parent)
        button = tk.Button(holder)
        with Image.open(path) as opened:
            image = opened.convert("RGBA")
            if image.size != ICON_SIZE:
                image = image.resize(ICON_SIZE, Image.LANCZOS)
        button.image = ImageTk.PhotoImage(image)
        button.config(image=button.image, command=partial(self._start_custom_type, name, minutes))
        self._custom_limit_buttons[name] = button
        add_tooltip(button, f"{name} ({minutes} min)")
        button.pack()
        remove = tk.Button(
            holder,
            text="×",
            command=partial(self._remove_pomodoro_type, name, path),
            font=("Segoe UI", 7, "bold"),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        remove.place(relx=1.0, rely=0.0, anchor="ne", width=16, height=16)
        remove.lift()
        plus = tk.Button(
            holder,
            text="+",
            command=partial(self._add, name),
            font=("Segoe UI", 7, "bold"),
            padx=0,
            pady=0,
            bd=1,
            highlightthickness=0,
        )
        plus.place(relx=1.0, rely=1.0, anchor="se", width=16, height=16)
        plus.lift()
        self._place_gear(holder, partial(self._edit_custom, name))
        holder.pack(side=tk.LEFT, padx=2)

    def _start_custom_type(self, name, minutes):
        self.start_work(None, CustomMode(name, minutes))
        self.root.title(f"{name} | {TITLE}")

    def _remove_pomodoro_type(self, name, path):
        delete_file(path)
        POMODOROS_CONFIG.delete_option(TYPES_SECTION, name)
        POMODOROS_CONFIG.delete_option(NUMBERS, name)
        if POMODOROS_CONFIG.has_option(CHECKLIST_TYPES_SECTION, name):
            POMODOROS_CONFIG.delete_option(CHECKLIST_TYPES_SECTION, name)
        self._update_custom_types()
        self._update_count_display()

    def _update_count_display(self):
        _name, pomodoro_emoji = self._builtin_label("pomodoro")
        parts = [self._format_count(pomodoro_emoji, POMODOROS_CONFIG.get_num(Mode.POMODORO.emoji), self._goal("pomodoro", 6))]
        builtins = {key: (mode, default) for key, _icon, mode, _command, default in self._builtin_pomodoros()}
        customs = {name: (goal, emoji) for name, goal, _minutes, emoji in self._custom_types()}
        shown = set()
        for (kind, key), _ident in self._visible_top_entries():
            if kind == "builtin":
                mode, default = builtins[key]
                goal = self._goal(key, 0 if default is None else default)
                _builtin_name, builtin_emoji = self._builtin_label(key)
                parts.append(self._format_count(builtin_emoji, POMODOROS_CONFIG.get_num(mode.emoji), goal))
            else:
                goal, emoji = customs[key]
                parts.append(self._format_count(emoji, POMODOROS_CONFIG.get_num(key), goal))
                shown.add(key)
        for name, (goal, emoji) in customs.items():
            if name not in shown:
                parts.append(self._format_count(emoji, POMODOROS_CONFIG.get_num(name), goal))
        cycle = self._cycle_label()
        if cycle:
            parts.append(cycle)
        self.pomo_count_var.set("  ".join(parts))
        self._disable_finished_icons()

    def _disable_finished_icons(self):
        for key, _icon, mode, _command, default in self._builtin_pomodoros():
            button = self._builtin_limit_buttons.get(key)
            if button is None:
                continue
            goal = self._goal(key, 0 if default is None else default)
            self._set_icon_enabled(button, POMODOROS_CONFIG.get_num(mode.emoji), goal)
        for name, button in self._custom_limit_buttons.items():
            record = self._custom_record(name)
            goal = 0 if record is None else record[0]
            self._set_icon_enabled(button, POMODOROS_CONFIG.get_num(name), goal)

    def _set_icon_enabled(self, button, count, goal):
        reached = goal > 0 and count >= goal
        button.config(state=tk.DISABLED if reached else tk.NORMAL)

    def _cycle_label(self):
        if not self.auto_cycle_var.get():
            return None
        done = self._cycle_done
        size = self._cycle_size()
        mode = self.engine.mode
        if mode is not None and mode.is_work() and (self.engine.is_running or self.engine.is_paused) and done < size:
            if self._cycle_type is None or self._pomodoro_type(mode) == self._cycle_type:
                done += 1
        return f"cycle {done}/{size}"

    def _play_sound(self, option):
        _play_timer_done_mp3(self._sound_path(option), self._volume())

    def _play_pomodoro_preview(self):
        self._play_sound("pomodoro")

    def _play_timer_up_sound(self, mode):
        option = "break" if not mode.is_work() else "pomodoro"
        _play_timer_done_mp3(self._sound_path(option), self._volume())

    def _sync_taskbar_progress(self, remaining_seconds, mode):
        total = self.session_total_seconds
        elapsed = total - max(0, remaining_seconds)
        state = 2 if mode is not None and not mode.is_work() else 4
        _set_taskbar_progress(self.root, max(0, elapsed), total, state)

    def add_start_handler(self, handler):
        self._start_handlers.append(handler)

    def add_stop_handler(self, handler):
        self._stop_handlers.append(handler)

    def add_pause_handler(self, handler):
        self._pause_handlers.append(handler)

    def add_resume_handler(self, handler):
        self._resume_handlers.append(handler)

    def add_close_handler(self, handler):
        self._close_handlers.append(handler)

    def add_setting_check(self, label, variable):
        self._setting_checks.append((label, variable))

    def _notify(self, handlers, *args):
        for handler in handlers:
            handler(*args)

    def _on_close(self):
        _stop_timer_done_sound()
        self.engine.stop()
        self._notify(self._close_handlers)
        self.root.destroy()

    def run(self):
        self.root.mainloop()

def _install_local_handlers(app):
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pomodoro_local.pyw")
    if not os.path.isfile(path):
        return
    spec = importlib.util.spec_from_file_location("pomodoro_local", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.install(app)

if __name__ == "__main__":
    PomodoroApp().run()
