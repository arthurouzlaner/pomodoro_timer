import sys
import os
import ctypes
from ctypes import wintypes
from pprint import pformat
from pathlib import Path
from functools import partial, reduce
try:
    from Tkinter import * # for Python2
    from Tkinter import TclError
except ImportError:
    from tkinter import * # for Python3
    from tkinter import TclError, _get_default_root
from PIL import Image, ImageTk
from time import sleep
from file_utils import get_images
from program_utils import open_in_npp, open_folder, open_in_paint_net
from widgets.TextIconButton import TextIconButton
from widgets.ToolTip import ToolTip
FONT = ('times', 18, 'italic')
BG_COLOR = "#A8D5C6"
FIELD_BG = "#F7FBF8"
INK = "#1A2E24"
BUTTON_BG = "#1E5C4A"
BUTTON_FG = "#F6FBF7"
BUTTON_ACTIVE = "#164736"
FOCUS_RING = "#B5833A"
I = 0

def _content_width(frame):
    width = max(frame.winfo_reqwidth(), 1)
    for child in frame.winfo_children():
        if getattr(child, "_ignore_scroll_size", False):
            continue
        width = max(width, child.winfo_reqwidth())
    return width

def _geometry_size(value):
    return value.split("+", 1)[0].split("-", 1)[0]

def _scroll_owner(widget):
    while widget is not None and getattr(widget, "_scroll_fit", None) is None:
        widget = getattr(widget, "master", None)
    return widget

def _scroll_setup(self, master, cnf):
    if master is None:
        master = _get_default_root()
    owner = master
    frame = getattr(master, "_scroll_frame", None)
    if frame is not None and getattr(self, "widgetName", None) not in ("toplevel", "menu"):
        master = frame
    _base_widget_setup(self, master, cnf)
    top = _scroll_owner(owner)
    if top is not None:
        top.after_idle(top._scroll_fit)

_base_widget_setup = BaseWidget._setup
BaseWidget._setup = _scroll_setup

def loop(tk):tk.lift();tk.call('wm', 'attributes', '.', '-topmost', True);tk.after_idle(tk.call, 'wm', 'attributes', '.', '-topmost', False);tk.mainloop()
def destroy(tk, *args):tk.destroy()
def add_escape_destroyer(tk):tk.bind('<Escape>', partial(destroy, tk))

def apply_focus_palette(tk):
    tk.configure(bg=BG_COLOR)
    tk.option_add("*Background", BG_COLOR)
    tk.option_add("*Foreground", INK)
    tk.option_add("*Entry.Background", FIELD_BG)
    tk.option_add("*Text.Background", FIELD_BG)
    tk.option_add("*Canvas.Background", BG_COLOR)
    tk.option_add("*Button.highlightBackground", BG_COLOR)
    tk.option_add("*Button.highlightColor", FOCUS_RING)

def get_tk(title="one liners", config=None):global I; I=0; tk = Tk(); tk.geometry('+1+1');tk.title(title);add_escape_destroyer(tk);add_config(tk, config);_add_f8_opener(tk);add_topmost_toggle(tk);enable_auto_scroll(tk);return tk
def get_image(path):return ImageTk.PhotoImage(Image.open(path))
def get_cb():tk=get_tk();cb=tk.clipboard_get();destroy(tk);return cb
def set_cb(text):tk=get_tk();tk.clipboard_clear();tk.clipboard_append(text);destroy(tk)
def run_on_cb(runnable):runnable(get_cb())
def apply_to_cb(runnable):set_cb(runnable(get_cb()))
def _set_topmost_title(tk, top):
    mark = " [top]"
    title = tk.title()
    if top and not title.endswith(mark):
        tk.title(title + mark)
    elif not top and title.endswith(mark):
        tk.title(title[:-len(mark)])
def toggle_always_on_top(tk, event=None):
    top = not tk.wm_attributes("-topmost")
    tk.wm_attributes("-topmost", top)
    _set_topmost_title(tk, top)
def set_always_on_top(tk):
    if not tk.wm_attributes("-topmost"):
        toggle_always_on_top(tk)

def _win32():
    if getattr(_win32, "user32", None) is not None:
        return _win32.user32, _win32.kernel32
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    user32.GetParent.argtypes = [wintypes.HWND]
    user32.GetParent.restype = wintypes.HWND
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    user32.AttachThreadInput.restype = wintypes.BOOL
    user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    user32.ShowWindow.restype = wintypes.BOOL
    user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    user32.SetForegroundWindow.restype = wintypes.BOOL
    user32.BringWindowToTop.argtypes = [wintypes.HWND]
    user32.BringWindowToTop.restype = wintypes.BOOL
    user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, wintypes.WPARAM]
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD
    _win32.user32 = user32
    _win32.kernel32 = kernel32
    return user32, kernel32

def _hwnd_int(hwnd):
    if not hwnd:
        return 0
    value = hwnd.value if isinstance(hwnd, ctypes.c_void_p) else hwnd
    return int(value or 0)

def _top_hwnd(tk):
    user32, _kernel32 = _win32()
    hwnd = wintypes.HWND(int(tk.winfo_id()))
    root = user32.GetAncestor(hwnd, 2)
    if _hwnd_int(root) not in (0, _hwnd_int(hwnd)):
        return root
    parent = user32.GetParent(hwnd)
    return parent or hwnd

def _is_foreground(tk):
    user32, _kernel32 = _win32()
    return _hwnd_int(user32.GetForegroundWindow()) == _hwnd_int(_top_hwnd(tk))

def _entry_focused(tk, widget):
    focused = tk.focus_get()
    return focused == widget or str(focused) == str(widget)

def _force_foreground(tk):
    user32, kernel32 = _win32()
    hwnd = _top_hwnd(tk)
    if _hwnd_int(user32.GetForegroundWindow()) == _hwnd_int(hwnd):
        return
    fg = user32.GetForegroundWindow()
    this_thread = kernel32.GetCurrentThreadId()
    fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    attached = False
    if fg_thread and fg_thread != this_thread:
        attached = bool(user32.AttachThreadInput(this_thread, fg_thread, True))
    user32.keybd_event(0x12, 0, 0, 0)
    user32.ShowWindow(hwnd, 9)
    user32.SetForegroundWindow(hwnd)
    user32.BringWindowToTop(hwnd)
    user32.keybd_event(0x12, 0, 2, 0)
    if attached:
        user32.AttachThreadInput(this_thread, fg_thread, False)

def focus_for_typing(tk, widget, tries=8):
    if tries <= 0:
        return
    try:
        alive = tk.winfo_exists() and widget.winfo_exists()
    except TclError:
        return
    if not alive:
        return
    set_always_on_top(tk)
    tk.deiconify()
    tk.lift()
    tk.update_idletasks()
    if not _is_foreground(tk):
        _force_foreground(tk)
    if not _entry_focused(tk, widget):
        widget.focus_force()
    if not _is_foreground(tk) or not _entry_focused(tk, widget):
        tk.after(40, partial(focus_for_typing, tk, widget, tries - 1))

def add_topmost_toggle(tk):
    tk.bind("<Control-t>", partial(toggle_always_on_top, tk))
    if tk.wm_attributes("-topmost"):
        _set_topmost_title(tk, True)
def show_text_in_tk(text,bg="lightgreen"):tk=get_tk();Label(tk,text=text,bg=bg,font=FONT,width=len(str(text))+10).pack();loop(tk)
def pack_text_in_tk(tk, text):Label(tk,text=text,bg="lightgreen",font=FONT,width=len(str(text))+10).pack()
def show_text_briefly(text):tk=get_tk();Label(tk,text=text,bg="lightgreen",font=FONT,width=len(str(text))+10).pack();tk.after(4500,lambda:tk.destroy());loop(tk)
def calculate_text_color(text):return "#%x" % ((sum(ord(letter) for letter in text)*50) % int(0xfff))
def show_text(text):text=pformat(text);tk=get_tk();w=Text(tk,borderwidth=0);w.insert(1.0,text);w.pack();w.configure(state="disabled", font=FONT);loop(tk)
def _add_f1_handler(tk, path, runnable):tk.bind("<F1>", lambda event: (tk.iconify(), runnable(path)))
def _add_f8_opener(tk):
    main_mod = sys.modules['__main__']
    if hasattr(main_mod, '__file__'):
        main_script_path = main_mod.__file__
        absolute_filepath = os.path.abspath(main_script_path)
        tk.bind("<F8>", lambda event: (tk.iconify(), open_in_npp(absolute_filepath)))
def add_config(tk, config):
    if config:
        _add_f1_handler(tk, config.get_path(), open_in_npp)
def add_folder(tk, path):_add_f1_handler(tk, path, open_folder)
def show_text_color_code_lines(text):
    tk=get_tk()
    for line in text:
        w=Text(tk,borderwidth=0, fg=calculate_text_color(line),height=1)
        w.insert(1.0,line + "\n")
        w.pack()
        w.configure(state="disabled", font=FONT)
    loop(tk)
def pretty(widget):widget.config(font=FONT, bg=BG_COLOR, fg=INK)
def big_font(widget): widget.config(font=FONT)
def clear_entry(event):entry=event.widget;entry.delete(0, "end");entry.insert(0, '');entry.config(fg = 'black')
def mainloop(tk):tk.lift();tk.call('wm', 'attributes', '.', '-topmost', True);tk.after_idle(tk.call, 'wm', 'attributes', '.', '-topmost', False);tk.mainloop()
def clear(tk):
    for widget in tk.winfo_children():
        widget.destroy()

def add_tooltip(tk, text):ToolTip(tk, text)
def add_button(tk, text=None, command=None, image=None, side=BOTTOM): b = Button(tk, text=text, image=image, command=command, font=FONT, bg=BUTTON_BG, fg=BUTTON_FG, activebackground=BUTTON_ACTIVE, activeforeground=BUTTON_FG, highlightbackground=BG_COLOR, highlightcolor=FOCUS_RING); b.pack(fill=BOTH, side=side); return b
def add_buttons(tk, names, command):clear(tk); map(lambda name: add_button(tk, name, command(name)), names)
def bind_to_image(tk,path):tk.bind('<F2>', lambda event:open_folder(path));tk.bind('<F1>', lambda event:open_in_paint_net(path));tk.bind('<F3>', lambda event:open_in_paint_net(path.replace("hotkey", "assets").replace(".png",".pdn")))
def add_image(tk,path):b = Button(tk);b.im = get_image(path);b.config(image=b.im);bind_to_image(tk,path);return b
def add_image_button(tk,path,cmd=None):b=Button(tk);b.im=ImageTk.PhotoImage(Image.open(path));b.config(image=b.im,command=cmd);return b
def grid(button,rows=6):global I; button.grid(column=I/rows, row=I%rows, ipadx=0, ipady=0);I+=1

def add_image_grid(tk,path,cmd,col):btn=add_image_button(tk,path,cmd);btn.grid(row=0,column=col,padx=4)

def add_command(button, command): button.config(command=command)
def add_label(tk, text, **packargs): label = Label(tk, text=text, bg=BG_COLOR, fg=INK); label.pack(packargs); return label
def add_image_label(tk, photo): label = Label(tk, image=photo); label.image = photo; label.pack(); return label

def add_frame(tk): frame = Frame(tk); frame.pack(); return frame

def _remember_fixed_geometry(tk):
    original = tk.geometry
    def geometry(value=None):
        if isinstance(value, str) and not tk._scroll_fitting:
            size = _geometry_size(value)
            if "x" in size:
                width, height = size.split("x", 1)
                if width.isdigit() and height.isdigit() and int(width) > 1 and int(height) > 1:
                    tk._scroll_fixed = True
                    tk._scroll_lock = (int(width), int(height))
        if value is None:
            return original()
        return original(value)
    tk.geometry = geometry

def _locked_size(tk):
    if not getattr(tk, "_scroll_fixed", False):
        return None
    return getattr(tk, "_scroll_lock", None)

def enable_auto_scroll(tk):
    if getattr(tk, "_scroll_frame", None) is not None:
        return
    apply_focus_palette(tk)
    canvas = Canvas(tk, highlightthickness=0, bd=0, bg=BG_COLOR)
    scrollbar = Scrollbar(tk, command=canvas.yview)
    frame = Frame(canvas, bg=BG_COLOR)
    tk._scroll_frame = frame
    tk._scroll_canvas = canvas
    tk._scroll_bar = scrollbar
    tk._scroll_fixed = False
    tk._scroll_lock = None
    tk._scroll_fitting = False
    window_id = canvas.create_window((0, 0), window=frame, anchor="nw")
    _remember_fixed_geometry(tk)

    def content_children():
        return frame.winfo_children()

    tk.winfo_children = content_children

    def fit(event=None):
        if tk._scroll_fitting:
            return
        tk._scroll_fitting = True
        req_w = _content_width(frame)
        req_h = max(frame.winfo_reqheight(), 1)
        max_h = max(tk.winfo_screenheight() - 100, 1)
        max_w = max(tk.winfo_screenwidth() - 40, 1)
        lock = _locked_size(tk)
        if lock:
            view_w, view_h = lock
        else:
            view_h = min(req_h, max_h)
            view_w = min(req_w, max_w)
        needs_scroll = req_h > view_h
        bar_w = scrollbar.winfo_reqwidth() if needs_scroll else 0
        canvas.configure(width=max(view_w - bar_w, 1) if lock else view_w, height=view_h)
        canvas.configure(scrollregion=(0, 0, req_w, req_h), bg=tk.cget("bg"))
        item_w = max(req_w, view_w - bar_w, 1) if lock else max(req_w, view_w, 1)
        canvas.itemconfigure(window_id, width=item_w)
        if needs_scroll and not scrollbar.winfo_ismapped():
            scrollbar.pack(side=RIGHT, fill=Y)
        elif scrollbar.winfo_ismapped() and not needs_scroll:
            scrollbar.pack_forget()
        if lock is None and tk.state() != "iconic":
            current = tk.geometry()
            size = _geometry_size(current)
            target = f"{min(view_w + bar_w, max_w)}x{view_h}"
            if size != target:
                tk.geometry(target + current[len(size):])
        tk._scroll_fitting = False

    def wheel(event):
        if frame.winfo_reqheight() > canvas.winfo_height():
            canvas.yview_scroll(int(-event.delta / 120), "units")

    frame.bind("<Configure>", fit)
    tk.bind("<MouseWheel>", wheel, add="+")
    canvas.pack(side=LEFT, fill=BOTH, expand=True)
    tk._scroll_fit = fit

def resize_to_content(tk):
    if tk.state() == "iconic":
        return
    frame = getattr(tk, "_scroll_frame", None)
    canvas = getattr(tk, "_scroll_canvas", None)
    tk.update_idletasks()
    if frame is None:
        width = max(tk.winfo_reqwidth(), 1)
        height = max(tk.winfo_reqheight(), 1)
    else:
        width = _content_width(frame)
        height = max(frame.winfo_reqheight(), 1)
    height = min(height, max(tk.winfo_screenheight() - 100, 1))
    width = min(width, max(tk.winfo_screenwidth() - 40, 1))
    if canvas is not None:
        canvas.configure(width=width, height=height)
    tk.geometry(f"{width}x{height}+{tk.winfo_x()}+{tk.winfo_y()}")
    tk.update_idletasks()
    fit = getattr(tk, "_scroll_fit", None)
    if fit is not None:
        fit()

def add_entry(tk, text="",**packargs): entry=Entry(tk,fg="darkgrey"); big_font(entry); entry.pack(packargs);entry.insert(0,text);entry.bind('<FocusIn>', clear_entry); return entry
def show_images(tk, path):clear(tk); map(lambda im:grid(add_image(tk,im)),get_images(path))
def show_image(tk, path):clear(tk); grid(add_image(tk,path))
def show_image_briefly(tk, path):clear(tk); add_image(tk,path).pack();tk.after(4000,lambda:tk.destroy());loop(tk)
def show_image_temporarily(tk, path):clear(tk); add_image(tk,path).pack();tk.after(12000,lambda:tk.destroy());loop(tk)
def show_image_buttons(tk, path, command):clear(tk);map(lambda im:grid(add_image_button(tk,im,command)),get_images(path))

def replace_in_cb(e1,e2):set_cb(get_cb().replace(e1.get(), e2.get()))
def replace_string():tk=get_tk();e1=add_entry(tk,"from");e2=add_entry(tk,"to");add_button(tk,"Replace",command=partial(replace_in_cb,e1,e2));loop(tk)

def new_window(tk, title="new wimdow"):window = Toplevel(tk);window.title(title);add_topmost_toggle(window);enable_auto_scroll(window);return window

def add_icon(tk, path):
    tk._base_icon_img = Image.open(path).convert("RGBA")
    tk._tk_icon = ImageTk.PhotoImage(tk._base_icon_img)
    tk.iconphoto(True, tk._tk_icon)

def countdown():cb=get_cb();secs=int(cb) if cb.isalnum() else 8;show_text_briefly("%.2s min %.2s sec" %(secs/60, secs%60));sleep(secs-1.5);show_text_in_tk("Done")

def choose(lst, action):
    TK = get_tk()
    for i, item in enumerate(lst):
        TextIconButton(TK, text=item, font=FONT, action=action).grid(row=i, sticky=W)
    mainloop(TK)


def assert_true(cond, message):
    if not cond:
        show_text_in_tk(message)
        raise ValueError
