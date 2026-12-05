"""Captures the audio of one process tree only (Windows process loopback, ctypes)."""
import ctypes as C
import uuid
from ctypes import wintypes as W

RATE, CHANNELS = 16000, 2
HRESULT = C.c_long


class GUID(C.Structure):
    _fields_ = [('b', C.c_ubyte * 16)]

    def __init__(self, text):
        super().__init__()
        self.b[:] = uuid.UUID(text).bytes_le


IID_UNKNOWN = '00000000-0000-0000-c000-000000000046'
IID_AGILE = '94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90'
IID_HANDLER = '41d949ab-9862-444a-80f6-c261334da5eb'
IID_AUDIO_CLIENT = GUID('1cb9ad4c-dbfa-4c32-b178-c2f568a703b2')
IID_CAPTURE_CLIENT = GUID('c8adbd64-e71e-48a0-a4de-185c395cd317')


class Params(C.Structure):
    _fields_ = [('type', W.DWORD), ('pid', W.DWORD), ('mode', W.DWORD)]


class PropVariant(C.Structure):
    _fields_ = [('vt', W.WORD), ('r1', W.WORD), ('r2', W.WORD), ('r3', W.WORD),
                ('size', W.ULONG), ('data', C.c_void_p)]


class WaveFormat(C.Structure):
    _pack_ = 1
    _fields_ = [('tag', W.WORD), ('channels', W.WORD), ('rate', W.DWORD), ('bytes_s', W.DWORD),
                ('align', W.WORD), ('bits', W.WORD), ('extra', W.WORD)]


def call(obj, index, argtypes, *args):
    """Calls method `index` of a COM object; raises on failure."""
    vtbl = C.cast(obj, C.POINTER(C.POINTER(C.c_void_p)))[0]
    fn = C.WINFUNCTYPE(HRESULT, C.c_void_p, *argtypes)(vtbl[index])
    hr = fn(obj, *args)
    if hr < 0:
        raise OSError('COM method %d failed: 0x%08X' % (index, hr & 0xffffffff))


kernel32 = C.WinDLL('kernel32', use_last_error=True)
kernel32.CreateEventW.restype = W.HANDLE
kernel32.CreateEventW.argtypes = [C.c_void_p, W.BOOL, W.BOOL, W.LPCWSTR]
kernel32.SetEvent.argtypes = [W.HANDLE]
kernel32.WaitForSingleObject.argtypes = [W.HANDLE, W.DWORD]
kernel32.CloseHandle.argtypes = [W.HANDLE]

_QI = C.WINFUNCTYPE(HRESULT, C.c_void_p, C.POINTER(GUID), C.POINTER(C.c_void_p))
_REF = C.WINFUNCTYPE(W.ULONG, C.c_void_p)
_DONE = C.WINFUNCTYPE(HRESULT, C.c_void_p, C.c_void_p)


class _Handler:
    """Minimal agile IActivateAudioInterfaceCompletionHandler."""

    def __init__(self):
        self.event = kernel32.CreateEventW(None, True, False, None)
        accepted = {bytes(GUID(i).b) for i in (IID_UNKNOWN, IID_AGILE, IID_HANDLER)}

        def query(this, iid, out):
            if bytes(iid.contents.b) in accepted:
                out[0] = this
                return 0
            out[0] = None
            return -2147467262  # E_NOINTERFACE

        def done(this, operation):
            kernel32.SetEvent(self.event)
            return 0

        self.funcs = (_QI(query), _REF(lambda this: 1), _REF(lambda this: 1), _DONE(done))
        self.vtbl = (C.c_void_p * 4)(*[C.cast(f, C.c_void_p) for f in self.funcs])
        self.obj = C.c_void_p(C.addressof(self.vtbl))
        self.pointer = C.addressof(self.obj)


class ProcessCapture:
    """16-bit stereo 16 kHz audio of process `pid` and its children."""

    def __init__(self, pid):
        C.WinDLL('ole32').CoInitializeEx(None, 0)
        params = Params(1, pid, 0)  # process loopback, include process tree
        prop = PropVariant(65, 0, 0, 0, C.sizeof(params), C.addressof(params))  # VT_BLOB
        self._handler = _Handler()
        operation = C.c_void_p()
        activate = C.WinDLL('mmdevapi').ActivateAudioInterfaceAsync
        activate.restype = HRESULT
        activate.argtypes = [W.LPCWSTR, C.POINTER(GUID), C.POINTER(PropVariant), C.c_void_p,
                             C.POINTER(C.c_void_p)]
        hr = activate('VAD\\Process_Loopback', C.byref(IID_AUDIO_CLIENT), C.byref(prop),
                      self._handler.pointer, C.byref(operation))
        if hr < 0 or kernel32.WaitForSingleObject(self._handler.event, 5000) != 0:
            raise OSError('Activation failed: 0x%08X' % (hr & 0xffffffff))
        result, self._client = HRESULT(), C.c_void_p()
        call(operation, 3, [C.POINTER(HRESULT), C.POINTER(C.c_void_p)], C.byref(result), C.byref(self._client))
        if result.value < 0:
            raise OSError('Activation failed: 0x%08X' % (result.value & 0xffffffff))
        fmt = WaveFormat(1, CHANNELS, RATE, RATE * CHANNELS * 2, CHANNELS * 2, 16, 0)
        # shared mode; loopback | event callback | auto convert; 200 ms buffer
        call(self._client, 3, [C.c_int, W.DWORD, C.c_longlong, C.c_longlong, C.POINTER(WaveFormat), C.c_void_p],
             0, 0x00020000 | 0x00040000 | 0x80000000, 2000000, 0, C.byref(fmt), None)
        self._ready = kernel32.CreateEventW(None, False, False, None)
        call(self._client, 13, [W.HANDLE], self._ready)
        self._capture = C.c_void_p()
        call(self._client, 14, [C.POINTER(GUID), C.POINTER(C.c_void_p)],
             C.byref(IID_CAPTURE_CLIENT), C.byref(self._capture))
        call(self._client, 10, [])

    def read(self, timeout_ms=100):
        """-> bytes captured since the last call (may be empty)."""
        kernel32.WaitForSingleObject(self._ready, timeout_ms)
        chunks = []
        while True:
            size = W.UINT()
            call(self._capture, 5, [C.POINTER(W.UINT)], C.byref(size))
            if not size.value:
                return b''.join(chunks)
            data, frames, flags = C.c_void_p(), W.UINT(), W.DWORD()
            call(self._capture, 3, [C.POINTER(C.c_void_p), C.POINTER(W.UINT), C.POINTER(W.DWORD),
                                    C.c_void_p, C.c_void_p],
                 C.byref(data), C.byref(frames), C.byref(flags), None, None)
            length = frames.value * CHANNELS * 2
            chunks.append(bytes(length) if flags.value & 2 else C.string_at(data, length))  # 2 = silent
            call(self._capture, 4, [W.UINT], frames.value)

    def close(self):
        call(self._client, 11, [])
        kernel32.CloseHandle(self._ready)


class _Entry(C.Structure):
    _fields_ = [('size', W.DWORD), ('usage', W.DWORD), ('pid', W.DWORD), ('heap', C.c_size_t),
                ('module', W.DWORD), ('threads', W.DWORD), ('parent', W.DWORD), ('priority', W.LONG),
                ('flags', W.DWORD), ('name', W.WCHAR * 260)]


def find_process(name):
    """-> pid of the top-most process with this exe name, or None."""
    kernel32.CreateToolhelp32Snapshot.restype = W.HANDLE
    kernel32.Process32FirstW.argtypes = kernel32.Process32NextW.argtypes = [W.HANDLE, C.POINTER(_Entry)]
    snap = kernel32.CreateToolhelp32Snapshot(2, 0)
    entry = _Entry(size=C.sizeof(_Entry))
    found = {}
    ok = kernel32.Process32FirstW(snap, C.byref(entry))
    while ok:
        if entry.name.lower() == name.lower():
            found[entry.pid] = entry.parent
        ok = kernel32.Process32NextW(snap, C.byref(entry))
    kernel32.CloseHandle(snap)
    return next((pid for pid, parent in found.items() if parent not in found), None)
