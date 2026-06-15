# debug.py
DEBUG_MODE = True

def debug_print(*args, **kwargs):
    if DEBUG_MODE:
        print(*args, **kwargs)
    else:
        pass  # In production, you might want to log this instead of printing
