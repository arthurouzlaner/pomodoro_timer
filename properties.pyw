from file_utils import get_file_content
import os

PATH = r"C:\Dropbox\pyconf" + "\\"
USER_PATH_PREFIX = os.environ['USERPROFILE']

def _get_text(path):
    return get_file_content(path)

def is_home_env():return USER_PATH_PREFIX.endswith("Arthur")

def intellij_niche_root_path(): return USER_PATH_PREFIX + r"\AppData\Local\JetBrains\IntelliJIdea2025.2\tomcat\Unnamed_NicheSites\work\Catalina\localhost\ROOT"
def desktop_path(): return USER_PATH_PREFIX + r"\Desktop"


def npp_path():
    if is_home_env():
        return _get_text(PATH + 'npp_path.txt').replace("Program Files (x86)", "Program Files")
    return _get_text(PATH + 'npp_path.txt')

def paint_net_path():
    return r"C:\Program Files\Paint.NET\paintdotnet.exe"

def temp_path(): return r"C:\temp" + "\\"
def winscp_path(): return r"C:\Program Files (x86)\WinSCP\WinSCP.exe"
def nircmd_path(): return r"C:\dropbox\nircmd.exe"
