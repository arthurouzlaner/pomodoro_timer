try:
    from Tkinter import Button,  Label # for Python2
except ImportError:
    from tkinter import Button, Label # for Python3

from PIL import Image, ImageTk
from widgets.ToolTip import ToolTip
from program_utils import open_in_npp

FONT = ('open sans', 18, 'italic')
LARGER_IMAGE_BG_COLOR = "#C5D9CE"
LANDSCAPE_BLOCK_SIZE = 256, 128
PORTRAIT_BLOCK_SIZE = 128, 256

class TextIconButton(Button):
    def __init__(self, master, text, icon_path=None, run=None, tooltip=False, data="", file_path="", font=None, to_shrink=True, action=None):
        from tk_utils import BG_COLOR, BUTTON_ACTIVE, BUTTON_BG, BUTTON_FG, FOCUS_RING
        self._tooltip_text = None
        Button.__init__(self, master)
        self.root = master
        self.font = font if font else FONT
        self._bg = BG_COLOR
        self._button_bg = BUTTON_BG
        self._button_fg = BUTTON_FG
        self._button_active = BUTTON_ACTIVE
        self.config(command=self.run, highlightthickness=5, highlightbackground=BG_COLOR, highlightcolor=FOCUS_RING)
        self.additional_configs()
        self.text = text
        self.data = data
        self.icon_path = icon_path
        self.file_path = file_path
        self.to_shrink = to_shrink
        self.badge_label = None
        if icon_path:
            try:
                im = Image.open(icon_path)
                if self.to_shrink and im.size != LANDSCAPE_BLOCK_SIZE and im.size != PORTRAIT_BLOCK_SIZE:
                    im.thumbnail(LANDSCAPE_BLOCK_SIZE, Image.LANCZOS)
                    self.config(bg=LARGER_IMAGE_BG_COLOR)
                self.im = ImageTk.PhotoImage(im)
                self.config(image=self.im)
            except FileNotFoundError:
                self.config(font=self.font, bg=self._button_bg, fg=self._button_fg, activebackground=self._button_active, activeforeground=self._button_fg, text=self.prefix() + text)
        else:
            self.config(font=self.font, bg=self._button_bg, fg=self._button_fg, activebackground=self._button_active, activeforeground=self._button_fg, text=self.prefix() + text)
        self.init_sub_buttons()
        self.bind('<Button-2>', self.get_mmouse_handler)
        self.bind('<Button-3>', self.get_rmouse_handler)
        if run:
            self.text = run
        if action:
            self.action = action
        if tooltip and text:
            ToolTip(self, text)
        self._tooltip_text = text if tooltip else None
        self.set_tooltip_text(text)
        
    def run(self):
        if self.action:
            self.action(self.text)
        else:
            exec(self.text)
       
    def prefix(self):
        return ""
       
    def refresh(self):
        self.__init__(self.root, self.text, self.icon_path) 
       
    def grid_buttons(self, i, columns=10, padding=1):
        self.grid(row=i // columns, column=i % columns, padx=padding, pady=padding)

    def to_show_button(self, path):
        return True

    def set_badge(self, badge):
       if not self.badge_label:
            self.badge_label = Label(self, bg="red", fg="white", font=("Arial", 12, "bold"), borderwidth=1, relief="solid")
            self.badge_label.place(relx=1.0, rely=0.0, anchor="ne", x=-15, y=2)
            if self._tooltip_text:
                ToolTip(self.badge_label, self._tooltip_text)
       self.badge_label.config(text=badge)

    def get_rmouse_handler(self, *args):
        pass

    def get_mmouse_handler(self, *args):
        open_in_npp(self.file_path)

    def init_sub_buttons(self):
        pass

    def additional_configs(self):
        pass
        
    def set_tooltip_text(self, text):
        pass
