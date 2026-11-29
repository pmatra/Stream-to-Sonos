"""Per-user Windows startup registration for the packaged tray app."""

from pathlib import Path
import winreg

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
PREFERENCE_KEY = r"Software\StreamToSonos"
RUN_NAME = "Stream to Sonos"
PREFERENCE_NAME = "StartWithWindows"


def read_value(path, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, path) as key:
            return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def startup_enabled():
    return bool(read_value(RUN_KEY, RUN_NAME))


def set_startup(executable, enabled):
    command = f'"{executable}"'
    if enabled and len(command) > 260:
        raise ValueError("Move Stream to Sonos to a shorter path before enabling startup.")
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, RUN_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, RUN_NAME)
            except FileNotFoundError:
                pass
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, PREFERENCE_KEY, 0, winreg.KEY_SET_VALUE) as key:
        winreg.SetValueEx(key, PREFERENCE_NAME, 0, winreg.REG_DWORD, int(enabled))


def initialize_startup(executable):
    preference = read_value(PREFERENCE_KEY, PREFERENCE_NAME)
    command = read_value(RUN_KEY, RUN_NAME)
    if preference is None:
        set_startup(executable, True)
        return True
    if preference and isinstance(command, str) and command.startswith('"') and command.endswith('"'):
        registered = Path(command[1:-1])
        if not registered.is_file() and Path(executable).is_file():
            set_startup(executable, True)
            return True
    return bool(command)
