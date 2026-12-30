import gi
gi.require_version("Atspi", "2.0")
from gi.repository import Atspi
import sys

desktop = Atspi.get_desktop(0)
target = int(sys.argv[1])
for index in range(desktop.get_child_count()):
    app = desktop.get_child_at_index(index)
    if app.get_process_id() != target:
        continue
    titles = [app.get_child_at_index(i).get_name() for i in range(app.get_child_count())]
    assert len(titles) == 2 and any("SECURITY.md" in title for title in titles), titles
    selected = next(title for title in titles if "CONTRIBUTING.md" in title)
    assert "freefall-demo." in selected and "Documents/ChatGPT" not in selected, selected
    print(selected)
    break
else:
    raise RuntimeError("Text Editor did not register with AT-SPI")
