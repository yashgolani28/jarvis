import os
from typing import List, Tuple
from core.config import settings
from core.execution_policy import path_is_within

class PermissionManager:
    @staticmethod
    def is_path_safe(path: str) -> Tuple[bool, str]:
        if path_is_within(path, settings.APPROVED_FOLDERS_LIST):
            return True, ""
        return False, "Path is outside approved directories or could not be resolved."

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
