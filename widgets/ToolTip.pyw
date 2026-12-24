try:
    import Tkinter as tk
except ImportError:
    import tkinter as tk

class ToolTip(object):
    def __init__(self, widget, text='widget info'):
        self.widget = widget
        self.text = text
        self.tw = None
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.close)

    def _tooltip_position(self):
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 5
        try:
            bbox = self.widget.bbox("insert")
            if bbox:
                x = self.widget.winfo_rootx() + bbox[0] + 20
                y = self.widget.winfo_rooty() + bbox[1] + 20
        except tk.TclError:
            pass
        return x, y

    def enter(self, event=None):
        self.close()
        x, y = self._tooltip_position()
        self.tw = tk.Toplevel(self.widget)
        self.tw.wm_overrideredirect(True)
        self.tw.wm_attributes("-topmost", True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        label = tk.Label(
            self.tw, text=self.text, justify='left',
            background='yellow', relief='solid', borderwidth=1,
            font=("times", "8", "normal"),
        )
        label.pack(ipadx=1)

    def close(self, event=None):
        if self.tw:
            self.tw.destroy()
            self.tw = None
