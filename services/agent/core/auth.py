import secrets

ALLOWED_ORIGINS = frozenset({
    "http://localhost:5173", "http://127.0.0.1:5173",
    "http://tauri.localhost", "https://tauri.localhost", "tauri://localhost"
})


def token_matches(expected, actual):
    return (isinstance(expected, str) and len(expected) >= 32
            and isinstance(actual, str)
            and secrets.compare_digest(expected.encode(), actual.encode()))
