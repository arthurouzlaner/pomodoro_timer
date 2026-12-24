try:
    from ConfigParser import RawConfigParser, ParsingError # for Python2
except ImportError:
    from configparser import RawConfigParser, ParsingError # for Python3

import os

from file_utils import get_files
from windows_utils import show_warning

DEFAULT_PATH = "config.ini"

# def parse_date(date_str):
    # return datetime.strptime(date_str.strip(), "%a %b %d %H:%M:%S %Y")

NUMBERS, IS = "numbers", "is"

class KeyValue:
    def __init__(self, key, value):
        self.key, self.value = key, value

class Value:
    def __init__(self, config, section, option):
        self._config, self._section, self._option = config, section, option
    @property
    def value(self):
        return self._config.get_value(self._section, self._option)
    @value.setter
    def value(self, new_value):
        self._config.set_value(self._section, self._option, new_value)

class IntValue:
    def __init__(self, config, section, option):
        self._config, self._section, self._option = config, section, option
    @property
    def value(self):
        return self._config.get_int_value(self._section, self._option)
    @value.setter
    def value(self, new_value):
        self._config.set_value(self._section, self._option, new_value)

class Config:
    @staticmethod
    def static_has_section(path, section):
        configParser = RawConfigParser(delimiters=('='), strict=False)
        self.path = path
        configParser.read(path, "utf8")
        return configParser.has_section(section)

    def __init__(self, path = DEFAULT_PATH):
        self.path = path
        self.config = self._create_parser()
        self._load()

    def _create_parser(self):
        parser = RawConfigParser(delimiters=('='), strict=False)
        parser.optionxform = str
        return parser

    def _load(self):
        try:
            self.config.read(self.path, "utf8")
        except ParsingError as e:
            show_warning("Config Parser Error: " + str(e))

    def _update(self):
        with open(self.path, 'w', encoding='utf-8') as configfile:
            self.config.write(configfile)

    def _add_section_if_needed(self, section):
        if self.config.sections().count(section) <= 0:
            self.config.add_section(section)

    def refresh(self):
        self.config = self._create_parser()
        self._load()

    def get_path(self):
        return self.path

    def get_options(self, section):
        return map(lambda op:op.replace("-#-", "="), self.config.options(section))

    def has_options(self, section):
        return len(self.config.options(section)) > 0

    def get_option_pairs(self, section):
        return map(lambda op:KeyValue(op.replace("-#-", "="), self.get_value(section, op)), self.config.options(section))

    def iterate_key_values(self, section):
        for option in self.get_options(section):
            yield option, self.get_value(section, option)

    def get_first_option(self, section):
        for option in self.get_options(section):
            return option

    def get_first_option_and_delete(self, section):
        first_option = self.get_first_option(section)
        self.delete_option(section, first_option)
        return first_option

    def get_first_value(self, section):
        for option in self.get_options(section):
            return self.get_value(section, option)

    def num_options(self, section):
        if self.config.has_section(section):
            return len(self.config.options(section))
        return 0

    def get_2_int_values_sum(self, section, option1, option2):
        return self.get_int_value(section, option1, 0) + self.get_int_value(section, option2, 0)

    def get_int_values_sum(self, section):
        return sum(self.get_int_value(section, option, 0) for option in self.get_options(section))

    def get_int_values_sum_and_clear(self, section):
        return sum(self.get_int_value_and_clear(section, option, 0) for option in self.get_options(section))

    def get_sections(self):
        return self.config.sections()

    def get_value(self, section, option):
        if self.config.has_option(section, option):
            return self.config.get(section, option)
        return None

    def get_int_value(self, section, option, default=0):
        if self.config.has_option(section, option):
            try:
                return int(self.config.get(section, option))
            except ValueError:
                return default
        return default

    def get_int_value_and_clear(self, section, option, default=0):
        int_value = self.get_int_value(section, option, default)
        self.delete_option(section, option)
        return int_value

    def clear_int_values(self, section):
        self.refresh()
        for option in self.config.options(section):
            self.config.set(section, option, 0)
        self._update()

    def clear_values(self, section):
        self.refresh()
        for option in self.config.options(section):
            self.config.set(section, option, "")
        self._update()

    def get_boolean_value(self, section, option):
        if self.config.has_option(section, option):
            return str(self.config.get(section, option)).lower() == "true"
        return False

    def get_boolean(self, section, option):
        return self.get_boolean_value(section, option)

    def get(self, section, option):
        return self.get_value(section, option)

    def increase_value(self, section, option, amount=1):
        self.refresh()
        self.set_value(section, option, self.get_int_value(section, option, 0) + amount)

    def decrease_value(self, section, option, amount=1):
        self.refresh()
        self.set_value(section, option, self.get_int_value(section, option, 1) - amount)

    def get_options_map(self, section):
        options_map = {}
        for option in self.config.options(section):
            options_map[option] = self.get_value(section, option)
        return options_map

    def get_values(self, section):
        return self.get_options_map(section).values()

    def get_random_option(self, section):
        import random
        random_option = random.choice(self.config.options(section))
        return random_option, self.get(section, random_option)

    def has_section(self, section):
        return self.config.has_section(section)

    def add_section(self, section):
        return self.config.add_section(section)

    def has_options(self, section):
        return self.num_options(section) > 0

    def has_option(self, section, option):
        return self.config.has_option(section, option)

    def delete_option(self, section, option):
        self.refresh()
        self.config.remove_option(section, option)
        self._update()

    def delete_section(self, section):
        self.refresh()
        self.config.remove_section(section)
        self._update()

    def clean_section(self, section):
        self.refresh()
        for option in self.config.options(section):
            self.config.remove_option(section, option)
        self._update()

    def clear_option(self, section, option):
        if section == NUMBERS:
            self.set_value(section, option, 0)
        else:
            self.set_value(section, option, "")

    def clear(self, section, option=None):
        if option:
            self.clear_option(section, option)
        else:
            for option in self.get_options(section):
                self.clear_option(section, option)

    def add_list_option(self, section, option):
        self.add_option(section, option, "")

    def add_option(self, section, option, value):
        self.set_value(section, option, value)

    def set_option(self, section, option, value):
        self.add_option(section, option, value)

    def set_value(self, section, option, value=None):
        if value is None:
            value = ""
        self.refresh()
        self._add_section_if_needed(section)
        self.config.set(section, option, value)
        self._update()

    def move_between_sections(self, from_section, to_section, options):
        self.refresh()
        for option in options:
            if self.config.has_option(from_section, option):
                value = self.config.get(from_section, option)
                self._add_section_if_needed(to_section)
                self.config.set(to_section, option, value)
                self.config.remove_option(from_section, option)
        self._update()

    def keep_last_options(self, amount, section):
        while len(self.get_options(section)) > amount:
            self.delete_option(section, self.get_options(section)[0])

    def is_true(self, option):
        return self.get_boolean_value(IS, option)

    def set_boolean(self, option, value="True"):
        self.set_value(IS, option, value)

    def clear_boolean(self, option):
        self.clear(IS, option)

    def log(self, option, value):
        self.set_value("log", option, value)

    def inc(self, option, amount=1):
        self.increase_value(NUMBERS, option, amount)

    def get_num(self, option):
        return self.get_int_value(NUMBERS, option)

    def set_num(self, option, value):
        self.set_value(NUMBERS, option, value)

    def clear_num(self, option):
        self.clear(NUMBERS, option)

    def clear_numbers(self):
        self.clear_int_values(NUMBERS)

    # def sort_by_values(self, section):
        # options_map = self.get_options_map(section)
        # sorted_map = sorted(options_map, key=lambda o: parse_date(o.getValue()))
        # options = []
        # options.

def validate_all_configs_ini_files():
    configs_dir = r"C:\Dropbox\Python\python_configs"
    ini_files = get_files(configs_dir, "ini")
    for ini_file in ini_files:
        Config(ini_file)

workspace = Config(r"C:\Dropbox\Python\python_configs\workspace.ini")
POMODOROS_CONFIG = Config(os.environ.get("POMODOROS_INI") or r"C:\Dropbox\Python\python_configs\pomodoros.ini")
DATASTORES_CONFIG = Config(r"C:\Dropbox\Python\python_configs\datastores.ini")
DATASTORES_UPDATES_CONFIG = Config(r"C:\Dropbox\Python\python_configs\datastores_updates.ini")
WORDS_CONFIG = Config(r"C:\Dropbox\Python\python_configs\words.ini")
ACTIVE_RECALL_CONFIG = Config(r"C:\Dropbox\Python\python_configs\active_recall.ini")
CHECKLISTS_CONFIG = Config(r"C:\Dropbox\refs\ini\checklists.ini")
EXECUTIONS_CONFIG = Config(r"C:\Dropbox\Python\python_configs\executions.ini")
DASHBOARD_CONFIG = Config(r"C:\Dropbox\Python\python_configs\dashboard.ini")
