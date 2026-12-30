import ctypes as c
import re
import subprocess

tree = subprocess.check_output(["xwininfo", "-root", "-tree"], text=True)
windows = {}
for line in tree.splitlines():
    match = re.match(r'\s*(0x[0-9a-f]+) "([^"]+)"', line)
    if not match:
        continue
    wid, title = match.groups()
    for filename in ("CONTRIBUTING.md", "SECURITY.md"):
        if filename in title:
            windows[filename] = (wid, title)
assert len(windows) == 2, tree

x11 = c.CDLL("libX11.so.6")
x11.XOpenDisplay.argtypes = [c.c_char_p]
x11.XOpenDisplay.restype = c.c_void_p
x11.XMoveResizeWindow.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_int, c.c_uint, c.c_uint]
x11.XSetInputFocus.argtypes = [c.c_void_p, c.c_ulong, c.c_int, c.c_ulong]
x11.XSync.argtypes = [c.c_void_p, c.c_int]
display = x11.XOpenDisplay(None)
assert display
processes = set()
for index, (wid, title) in enumerate(sorted(windows.values(), key=lambda item: item[1])):
    prop = subprocess.check_output(["xprop", "-id", wid, "_NET_WM_PID"], text=True)
    processes.add(int(prop.rsplit(" ", 1)[-1]))
    x11.XMoveResizeWindow(display, int(wid, 16), 40 + 620 * index, 128, 580, 330)
x11.XSetInputFocus(display, int(windows["CONTRIBUTING.md"][0], 16), 1, 0)
x11.XSync(display, 0)
assert len(processes) == 1, processes
print(next(iter(processes)))
