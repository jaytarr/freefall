from pathlib import Path
import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

directory = Path(sys.argv[1])
css = Gtk.CssProvider()
css.load_from_data(b"""
window { background: #131c2d; color: #e6edf8; }
.title { font-size: 31px; font-weight: bold; color: #e6edf8; }
.detail { font-family: monospace; font-size: 18px; color: #dceaff; }
""")
screen = Gtk.Window().get_screen()
Gtk.StyleContext.add_provider_for_screen(screen, css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

def panel(x, y, width, height):
    window = Gtk.Window()
    window.set_decorated(False)
    window.set_default_size(width, height)
    window.move(x, y)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
    box.set_border_width(22)
    window.add(box)
    return window, box

def label(box, style, value=""):
    widget = Gtk.Label(label=value)
    widget.set_xalign(0.0)
    widget.get_style_context().add_class(style)
    box.pack_start(widget, False, False, 0)
    return widget

top, header = panel(40, 16, 1200, 94)
label(header, "title", "Freefall #2868   |   Linux window isolation")
label(header, "detail", "GNOME Text Editor   ·   Freefall project documentation   ·   Isolated X11 session")
bottom, panel_body = panel(40, 477, 1200, 300)
title = label(panel_body, "title")
detail = label(panel_body, "detail")
last = None

def refresh():
    global last
    path = directory / "stage"
    text = path.read_text() if path.is_file() else "Window isolation regression\nStarting fixture"
    if text != last:
        heading, _, lines = text.partition("\n")
        title.set_label(heading)
        detail.set_label(lines)
        last = text
    return True

top.show_all()
bottom.show_all()
refresh()
GLib.timeout_add(80, refresh)
Gtk.main()
