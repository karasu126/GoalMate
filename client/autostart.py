import os
import sys
from pathlib import Path

APP_NAME = "GoalMate"

def get_executable_command() -> str:
    """
    Constructs the absolute command to execute the main script.
    """
    client_dir = Path(__file__).resolve().parent
    main_script = client_dir / "main.py"
    
    # Path to virtual env python
    if sys.platform == "win32":
        venv_python = client_dir.parent / ".venv" / "Scripts" / "python.exe"
    else:
        venv_python = client_dir.parent / ".venv" / "bin" / "python"
        
    if not venv_python.exists():
        venv_python = Path(sys.executable)
        
    return f'"{venv_python}" "{main_script}"'

def enable_autostart() -> bool:
    """
    Registers the application to run automatically on system boot.
    Supports both Windows (via Registry) and Linux (via ~/.config/autostart).
    """
    cmd = get_executable_command()
    
    # =================================================================
    # Windows Autostart Configuration (via Registry HKEY_CURRENT_USER)
    # =================================================================
    if sys.platform == "win32":
        try:
            import winreg
            # Open registry key for current user startup programs
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )
            # Write registry entry (Value name: GoalMate, Value data: python executable path)
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
            winreg.CloseKey(key)
            return True
        except Exception as e:
            print(f"[Autostart Error] Windows Registry write failed: {e}")
            return False
            
    # =================================================================
    # Linux/WSL Autostart Configuration (via .desktop file)
    # =================================================================
    else:
        try:
            autostart_dir = Path.home() / ".config" / "autostart"
            autostart_dir.mkdir(parents=True, exist_ok=True)
            launcher_file = autostart_dir / "goalmate.desktop"
            
            desktop_entry = f"""[Desktop Entry]
Type=Application
Exec={cmd}
Hidden=false
NoDisplay=false
X-GNOME-Autostart-enabled=true
Name={APP_NAME}
Comment=AI-powered accountability desktop background coach
Icon=utilities-system-monitor
Categories=Utility;
"""
            with open(launcher_file, "w", encoding="utf-8") as f:
                f.write(desktop_entry)
            os.chmod(launcher_file, 0o755)
            return True
        except Exception as e:
            print(f"[Autostart Error] Linux desktop entry write failed: {e}")
            return False

def disable_autostart() -> bool:
    """
    Removes the application from system autostart.
    """
    # Windows Cleanup
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_SET_VALUE
            )
            winreg.DeleteValue(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return True  # Already disabled
        except Exception as e:
            print(f"[Autostart Error] Windows Registry delete failed: {e}")
            return False
            
    # Linux Cleanup
    else:
        try:
            launcher_file = Path.home() / ".config" / "autostart" / "goalmate.desktop"
            if launcher_file.exists():
                launcher_file.unlink()
            return True
        except Exception as e:
            print(f"[Autostart Error] Linux desktop entry delete failed: {e}")
            return False

def is_autostart_enabled() -> bool:
    """
    Checks if the application is currently registered to auto-start.
    """
    # Windows Check
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Run",
                0,
                winreg.KEY_READ
            )
            # If value exists, it is enabled
            winreg.QueryValueEx(key, APP_NAME)
            winreg.CloseKey(key)
            return True
        except FileNotFoundError:
            return False
        except Exception:
            return False
            
    # Linux Check
    else:
        launcher_file = Path.home() / ".config" / "autostart" / "goalmate.desktop"
        return launcher_file.exists()
