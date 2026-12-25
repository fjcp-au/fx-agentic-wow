"""
Whether this process runs inside the sandbox, as the kernel says: an argument or a variable can't claim otherwise
"""

import os


def is_sandboxed() -> bool:
    """
    macOS's sandbox_check on this process; when it can't be asked (no ctypes, no such function), the answer is yes, so the tests that run outside the sandbox never run on a doubt
    """
    try:
        import ctypes

        check          = ctypes.CDLL(None).sandbox_check
        check.argtypes = [ctypes.c_int, ctypes.c_char_p, ctypes.c_int]
        check.restype  = ctypes.c_int
        return check(os.getpid(), None, 0) != 0
    except (ImportError, OSError, AttributeError):
        return True
