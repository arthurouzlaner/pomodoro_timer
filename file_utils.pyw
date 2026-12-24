import os as _os
import random
from pathlib import Path
import glob as _glob
import shutil as _shutil
import datetime as _datetime
import subprocess as _subprocess
IMAGES = ["gif", "png", "bmp", "jpg"]


def update_file(path, from_to_dict, to_delete_list=None, put_after_dict=None):
    import re
    with open(path, "r+") as file:
        content = file.read()
        for from_, to_ in from_to_dict.items():
            content = re.sub(from_, to_, content)
            # content = content.replace(from_, to_)
        if to_delete_list:
            for str_to_delete in to_delete_list:
                content = content.replace(str_to_delete, "")
        if put_after_dict:
            for base, addition in put_after_dict.items():
                content = content.replace(base, base + addition)
        file.seek(0)
        file.write(content)
        file.truncate()

def replace_in_file(path, from_to_dict):
    update_file(path, from_to_dict)

def write_text_to_file(file_path: str, text: str):
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(text)

def append_text_to_file(file_path: str, text: str):
    with open(file_path, "a", encoding="utf-8") as f:
        f.write(text)

def filenames_recursive(dir_path):return sum((f[2] for f in _os.walk(dir_path)),[])
def specific_filenames_recursive(dir_path, ext):return (f for f in filenames_recursive(dir_path) if f.endswith(ext))
def filepaths_recursive(dir_path):return sum(([p+ "\\" + d for d in f] for p,b,f in _os.walk(dir_path)),[])
def specific_filepaths_recursive(dir_path, ext):return (fs for fs in filepaths_recursive(dir_path) if fs.endswith(ext))
def filepaths_in_dir(dir_path):return _glob.glob(dir_path + "\\*.*")
def get_images(dir_path):return [im for im in _glob.glob(dir_path.strip('"') + '\\*.*') if im[-3:].lower() in IMAGES]
def get_all_files(dir_path):return _glob.glob(dir_path + '\\*.*')
def get_files(dir_path,ext):return _glob.glob(dir_path + '\\*.' + ext)
def get_folderpaths(dir_path,ext):return _glob.glob(dir_path + '\\*.' + ext)
def are_files_equal(p1,p2):f1=open(p1,'r');f2=open(p2);c1,c2=f1.read(),f2.read();f1.close();f2.close();return c1==c2
def get_file_lines(path): f=open(path,"r", encoding="utf8");lines = f.readlines(); f.close(); return lines
def get_file_content(path): f=open(path,"r");content = f.read(); f.close(); return content
def get_filename(path): return Path(path).name
def get_extension(path): return Path(path).suffix
def get_filename_no_extension(path): return Path(path).name[:-len(get_extension(path))]
def is_sub_file(dir, file_or_dir):
    (dir, file_or_dir) = (dir.replace("\\\\", "\\"), file_or_dir.replace("\\\\", "\\"))
    return (_os.path.isdir(dir) and file_or_dir.startswith(dir)) and (_os.path.isfile(file_or_dir) or _os.path.isdir(file_or_dir))

def delete_folder_contents(folder_path):
    for path in filepaths_in_dir(folder_path):
        _os.remove(path)

def delete_file(path):
    try:
        _os.remove(path)
    except FileNotFoundError:
        pass
def get_random_file(path): return random.choice(get_all_files(path))

def get_parent_path(path): return _os.path.abspath(_os.path.join(path, _os.pardir))
def get_2nd_parent_path(path): return get_parent_path(get_parent_path(path))
def are_same_path(p1, p2): return _os.path.normpath(p1).lower() == _os.path.normpath(p2).lower()

def open_dir(path): _subprocess.Popen(['explorer', path])
def get_dirs(path): return next(_os.walk(path))[1]
def is_dir(path): return _os.path.isdir(path)

def copy_folder_images(p1, p2, filter_func=all):
    for image_file in get_images(p1):
        if(filter_func(image_file)):
            _shutil.copy(image_file, p2)

def assert_file_exists(path):
    if not is_path_exists(path):
        print(path + " doesn't exist")

def assert_line_in_path(path, line):
    assert line in get_file_lines(path), "path :" + path + " should contain the line: " + line

def assert_no_line_in_path(path, line):
    assert line not in get_file_lines(path), "path :" + path + " shouldn't contain the line: " + line

def is_path_exists(path):
    return Path(path).exists()

def copy_and_rename(from_path, to_path):
    to_dir = _os.path.dirname(to_path)
    if to_dir and not _os.path.exists(to_dir):
        _os.makedirs(to_dir)

    _shutil.copy(from_path, to_path)

def get_file_creation_timestamp(path):
    return _datetime.datetime.fromtimestamp(Path(path).stat().st_mtime)

def was_created_in_the_last_x_hours(path, hours):
    return (_datetime.datetime.now() - _datetime.timedelta(hours=hours)) < get_file_creation_timestamp(path)

def get_key_value_csv(path):
    with open(path, "r") as file:
        data = file.read()
        return data.split(',')
