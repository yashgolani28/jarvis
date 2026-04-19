import pywinauto
from pywinauto import Application, Desktop
from typing import List, Dict, Any, Optional
import os

class UIService:
    def __init__(self):
        self.desktop = Desktop(backend="uia")

    def list_windows(self) -> List[Dict[str, str]]:
        windows = []
        for win in self.desktop.windows():
            title = win.window_text()
            if title:
                windows.append({
                    "title": title,
                    "class_name": win.class_name(),
                    "handle": hex(win.handle)
                })
        return windows

    def find_window(self, title_re: str):
        try:
            return self.desktop.window(title_re=title_re)
        except:
            return None

    def click_element(self, window_title: str, control_name: str):
        win = self.find_window(window_title)
        if win:
            win.child_window(title=control_name).click()
            return True
        return False

    def type_text(self, window_title: str, text: str, control_name: Optional[str] = None):
        win = self.find_window(window_title)
        if win:
            if control_name:
                win.child_window(title=control_name).type_keys(text, with_spaces=True)
            else:
                win.type_keys(text, with_spaces=True)
            return True
        return False

ui_service = UIService()
