"""Packaged Windows entry point; keep the installer informed while in use."""
import ctypes
from ctypes import wintypes

MUTEX_NAME = r"SchoolTimer.3AAAB8B7-4C8F-4FCD-B4C7-36C6A46A0E92"


class SecurityAttributes(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", wintypes.LPVOID),
        ("bInheritHandle", wintypes.BOOL),
    ]


def running_mutexes():
    """Share a lifetime marker across Windows sessions (not a single-instance lock)."""
    advapi = ctypes.WinDLL("advapi32", use_last_error=True)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    convert = advapi.ConvertStringSecurityDescriptorToSecurityDescriptorW
    convert.argtypes = [wintypes.LPCWSTR, wintypes.DWORD,
                        ctypes.POINTER(wintypes.LPVOID), ctypes.POINTER(wintypes.DWORD)]
    convert.restype = wintypes.BOOL
    descriptor = wintypes.LPVOID()
    # Authenticated users can open the same mutex from different logon sessions.
    if not convert("D:(A;;GA;;;SY)(A;;GA;;;BA)(A;;GA;;;AU)", 1,
                   ctypes.byref(descriptor), None):
        raise ctypes.WinError(ctypes.get_last_error())
    attrs = SecurityAttributes(ctypes.sizeof(SecurityAttributes), descriptor, False)
    create = kernel.CreateMutexW
    create.argtypes = [ctypes.POINTER(SecurityAttributes), wintypes.BOOL, wintypes.LPCWSTR]
    create.restype = wintypes.HANDLE
    free = kernel.LocalFree
    free.argtypes = [wintypes.LPVOID]
    free.restype = wintypes.LPVOID
    try:
        local = create(ctypes.byref(attrs), False, MUTEX_NAME)
        if not local:
            raise ctypes.WinError(ctypes.get_last_error())
        global_handle = create(ctypes.byref(attrs), False, "Global\\" + MUTEX_NAME)
        return local, global_handle
    finally:
        free(descriptor)


if __name__ == "__main__":
    # Keep the handle open until process termination, including Qt cleanup.
    _running = running_mutexes()
    from sch_timer.app import main
    raise SystemExit(main())
