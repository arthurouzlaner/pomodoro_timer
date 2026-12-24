import win32clipboard
import io
import os.path
from PIL import Image
import ctypes
import subprocess
from properties import npp_path, temp_path, winscp_path, nircmd_path, paint_net_path
from file_utils import is_dir, get_parent_path

def open_with_winscp():
    subprocess.Popen(winscp_path())

def open_in_npp(path):
    subprocess.Popen(npp_path() + " " + path)

def open_in_paint_net(path):
    subprocess.Popen(paint_net_path() + " " + path)

def open_folder(path):
    import os
    if is_dir(path):
        os.startfile(path)
    else:
        os.startfile(get_parent_path(path))

def create_graph_png(path):
    subprocess.Popen(r"dot -T png -o %s.png %s" % (temp_path() + "graph", path))

def create_graph_pdf(path):
    subprocess.Popen(r"dot -T pdf -o %s.pdf %s" % (temp_path() + "graph", path))

def image_file_to_cb(path):
    try:
        img = Image.open(path)
        bg = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode in ('RGBA', 'LA') or (img.mode == 'P' and 'transparency' in img.info):
            bg.paste(img, mask=img.convert('RGBA').split()[3])
            dib_img = bg
        else:
            dib_img = img.convert("RGB")

        output = io.BytesIO()
        dib_img.save(output, "BMP")
        dib_data = output.getvalue()[14:] # Strip the 14-byte header
        output.close()

        with open(path, "rb") as f:
            png_data = f.read()

        win32clipboard.OpenClipboard()
        win32clipboard.EmptyClipboard()

        png_fmt = win32clipboard.RegisterClipboardFormat("PNG")
        win32clipboard.SetClipboardData(png_fmt, png_data)

        win32clipboard.SetClipboardData(win32clipboard.CF_DIB, dib_data)

        win32clipboard.CloseClipboard()
        return

    except Exception as e:
        print(f"Python clipboard copy failed: {e}. Falling back to nircmd...")

def uninstall_anydesk():
    from file_utils import delete_folder_contents
    delete_folder_contents(os.path.expanduser('~') + r"\AppData\Roaming\AnyDesk")
    from cb_utils import cb_instance
    cb_instance().set("1415503620")

def show_warning(message):
    ctypes.windll.user32.MessageBoxW(0, message, "Warning", 0x30)  # MB_ICONWARNING

if __name__=="__main__":
    uninstall_anydesk()
