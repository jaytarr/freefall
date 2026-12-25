import asyncio
import io
import json
import os
from pathlib import Path
import sys

from PIL import Image
from websockets.asyncio.server import serve

directory, baseline, patched, pid, baseline_test, patched_test = sys.argv[1:]
directory = Path(directory)

def stage(title, *lines):
    content = "\n".join((title, *lines))
    (directory / "stage.tmp").write_text(content)
    (directory / "stage.tmp").replace(directory / "stage")

async def run(executable, selected):
    result = asyncio.get_running_loop().create_future()
    touches_selected = directory / "Selected.clicked"
    touches_sibling = directory / "Sibling.clicked"

    async def brain(ws):
        async def send(kind, data):
            event = {"type": kind, "id": "fixture", "session": "s_1", "ts": 1.0, "data": data}
            await ws.send(json.dumps(event))

        seq = None
        table = None
        try:
            async for msg in ws:
                if isinstance(msg, bytes):
                    if selected:
                        frame = Image.open(io.BytesIO(msg[13:])).convert("RGB")
                        assert frame.getextrema() == ((0, 0), (0, 0), (0, 0)), "expected a blank frame"
                    continue
                event = json.loads(msg)
                kind = event["type"]
                data = event["data"]
                if kind == "session.create":
                    await send("session.created", {"session": "s_1", "brain": "fixture", "provider": "fake:demo"})
                elif kind == "media.frame.meta":
                    seq = data["seq"]
                elif kind == "ax.elements" and "elements" in data:
                    table = data
                elif kind == "input.text.append":
                    assert table and seq is not None
                    buttons = {
                        e["title"]: e["n"]
                        for e in table["elements"]
                        if (e.get("title") or "").endswith(" button") and "n" in e
                    }
                    print(("PR: " if selected else "main: ") + ", ".join(sorted(buttons)), flush=True)
                    if not selected:
                        assert set(buttons) == {"Selected button", "Sibling button"}, buttons
                        await send("task.updated", {"task_id": 1, "state": "done", "title": "window scope"})
                        result.set_result(buttons)
                        return
                    assert set(buttons) == {"Selected button"}, buttons
                    n = buttons["Selected button"]
                    await send("computer.commands", {"cmds": [{
                        "cmd_id": "selected", "line": f"press #{n}", "frame_seq": seq,
                        "mode": "background", "element": {"table": table["table"], "n": n}
                    }]})
                elif kind == "computer.command.results":
                    checked = data["results"][0]
                    assert checked["ok"] and checked["observed"]["via"] == "ax-press", checked
                    assert touches_selected.is_file() and not touches_sibling.exists()
                    await send("task.updated", {"task_id": 1, "state": "done", "title": "window scope"})
                    result.set_result(checked)
                    return
        except Exception as error:
            if not result.done():
                result.set_exception(error)
            raise

    async with serve(brain, "127.0.0.1", 0) as server:
        port = server.sockets[0].getsockname()[1]
        command = [executable, "--brain", f"ws://127.0.0.1:{port}/v1/session", "--private", f"pid:{pid}"]
        if selected:
            command += ["--window-title", "Selected fixture"]
        command += ["--text", "Press the selected button", "--mode", "background", "--yes", "--seconds", "9"]
        env = {name: value for name, value in os.environ.items() if name not in {"HOME", "USERPROFILE"}}
        proc = await asyncio.create_subprocess_exec(
            *command, env=env, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT
        )
        output, _ = await asyncio.wait_for(proc.communicate(), 14)
        print(output.decode(), end="", flush=True)
        assert proc.returncode == 0 and result.done(), (proc.returncode, result.done())
        return result.result()

async def main():
    stage("Starting the baseline", "main a85dec9  ·  --private pid:<fixture>")
    before = await run(baseline, False)
    stage("Before   ·   main a85dec9", "Controls the brain received:", *(f"  {title}" for title in sorted(before)), "", "FAIL: the sibling control is visible to the brain.")
    await asyncio.sleep(5.5)
    stage("Applying the same check to PR #2868", '72dfbbb  ·  --private pid:<fixture> --window-title "Selected fixture"')
    await asyncio.sleep(1.3)
    await run(patched, True)
    stage("After   ·   PR #2868", "Controls the brain received:", "  Selected button", "", "PASS: only the selected button activated.", "The frame was blank. The sibling received no input.")
    await asyncio.sleep(5.5)
    assert "sibling control reached the element table" in Path(baseline_test).read_text()
    assert "window_scope_excludes_a_same_process_sibling_and_expires_on_close ... ok" in Path(patched_test).read_text()
    stage("Automated regression results", "Baseline on main: sibling control reached the element table", "PR window-scope regression: passed", "PR consent separation regression: passed", "", "Raw output and exact commands are linked on the PR.")
    await asyncio.sleep(6)

asyncio.run(main())
