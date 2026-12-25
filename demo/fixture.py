from pathlib import Path
import sys

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

directory = Path(sys.argv[1])
GLib.set_prgname("freefall-window-fixture")
windows = []
for label, x in (("Selected", 40), ("Sibling", 660)):
    window = Gtk.Window(title=f"{label} fixture")
    window.set_decorated(False)
    window.set_default_size(580, 282)
    window.move(x, 126)
    body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20)
    body.set_border_width(32)
    heading = Gtk.Label()
    heading.set_halign(Gtk.Align.START)
    heading.set_markup(f"<span size='23000' weight='bold'>{label} window</span>")
    info = Gtk.Label(label="Ready")
    info.set_halign(Gtk.Align.START)
    button = Gtk.Button(label=f"{label} button")
    def clicked(_, label=label, info=info):
        (directory / f"{label}.clicked").touch()
        info.set_label("Activated by Freefall")
    button.connect("clicked", clicked)
    body.pack_start(heading, False, False, 8)
    body.pack_start(info, True, True, 0)
    body.pack_start(button, False, False, 0)
    window.add(body)
    window.show_all()
    windows.append(window)

def repaint():
    for window in windows:
        window.queue_draw()
    return True

GLib.timeout_add(120, repaint)
(directory / "fixture-ready").touch()
Gtk.main()
