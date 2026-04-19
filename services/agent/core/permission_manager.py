import os
from typing import List, Tuple
from core.config import settings

class PermissionManager:
    @staticmethod
    def is_path_safe(path: str) -> Tuple[bool, str]:
        try:
            abs_path = os.path.abspath(path)
            abs_path = abs_path.lower()
            
            is_approved = False
            for approved_folder in settings.APPROVED_FOLDERS_LIST:
                approved_abs = os.path.abspath(approved_folder).lower()
                if abs_path.startswith(approved_abs):
                    is_approved = True
                    break
            
            if not is_approved:
                return False, f"Path '{path}' is outside approved directories."
            
            return True, ""
        except Exception as e:
            return False, f"Error validating path: {str(e)}"

    @staticmethod
    def is_app_approved(app_name: str) -> bool:
        if settings.GLOBAL_APP_CONTROL:
            return True
            
        base_name = os.path.basename(app_name).lower()
        for approved_app in settings.APPROVED_APPS_LIST:
            if base_name == approved_app.lower() or app_name.lower() == approved_app.lower():
                return True
        return False

permission_manager = PermissionManager()
