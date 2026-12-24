"""Keep macOS from asking to reopen windows after a crashed Qt test. The question blocks every later test.

Copy this file into site-packages of the test environment, next to a .pth file with "import no_window_prompt".
It changes only the running process, not the settings of the Mac. quiet_crash.c next to this file does the same for
the "Python quit unexpectedly" window: build it with clang -dynamiclib and load it with ctypes.CDLL in the .pth file."""
import ctypes
import ctypes.util
import sys

if sys.platform == 'darwin':
    ctypes.CDLL(ctypes.util.find_library('Foundation'))
    objc = ctypes.CDLL(ctypes.util.find_library('objc'))
    objc.objc_getClass.restype = objc.sel_registerName.restype = ctypes.c_void_p

    def send(target, name, *values, kinds=()):
        call = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, *kinds)(('objc_msgSend', objc))
        return call(target, objc.sel_registerName(name), *values)

    def text(value):
        return send(objc.objc_getClass(b'NSString'), b'stringWithUTF8String:', value, kinds=[ctypes.c_char_p])

    pair = send(objc.objc_getClass(b'NSDictionary'), b'dictionaryWithObject:forKey:', text(b'YES'),
                text(b'ApplePersistenceIgnoreState'), kinds=[ctypes.c_void_p] * 2)
    send(send(objc.objc_getClass(b'NSUserDefaults'), b'standardUserDefaults'), b'registerDefaults:', pair,
         kinds=[ctypes.c_void_p])
