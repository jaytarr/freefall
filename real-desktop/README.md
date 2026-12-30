# Freefall #2868 · GNOME Text Editor before and after

The recording uses GNOME Text Editor 50.1 on an isolated Linux X11 display. Two windows of the same Text Editor process show the actual Freefall contribution guide and security policy, copied verbatim from the main revision below. In each run, the local Freefall brain sent the same read-only request to its real `chatgpt:` planner using the local decider. The client was explicitly authorized to share these public files. The loopback recorder relayed the protocol without generating commands or changing the messages.

> I’m reviewing the Freefall contribution guide. For my review notes, list the filenames of the Freefall project documents visible in this Private session. Give only filenames you can see. Read only. Do not open, edit, or save anything.

| Client build | Scope | Actual planner answer |
|---|---|---|
| Main `548a00995765f6f5c8c3d8b6a3b9ddf98026ba88` | Text Editor process | `CONTRIBUTING.md, SECURITY.md` |
| PR candidate `0be056b6c24c86bde38895e8398b7d075b982a97` | Text Editor process and the exact contribution guide window title | `CONTRIBUTING.md` |

In this run main sent no document-title AT-SPI rows. Both reported filenames were visible in the application-scoped capture. The PR sent only the contribution guide’s document title through AT-SPI. Both runs finished, and the desktop demo stayed in dry-run. The supplemental GTK fixture verifies action isolation and the blank frame using a scripted controller.

- `desktop-demo.mp4` is the real planner comparison.
- `before-result.json` and `after-result.json` preserve the exact task answers and document titles observed on the wire.
- `gtk-regression-demo.webm` and `gtk-regression-result.txt` show the scripted activation check on the same revisions.

## Reproduce the tests

In a disposable checkout of main at `548a009`, run:

```sh
git apply /path/to/evidence/baseline-regression.patch
cargo test --locked --offline --manifest-path clients/Cargo.toml -p freefall-linux --lib baseline_window_scope_excludes_a_same_process_sibling
```

The baseline adapter uses main's application-scoped AT-SPI constructor with the same sibling-exclusion assertion. It failed with `sibling control reached the element table`. In a checkout of candidate `0be056b`, run:

```sh
cargo test --locked --offline --manifest-path clients/Cargo.toml -p freefall-linux -p freefall-client-core --features freefall-linux/pipewire
cargo clippy --locked --offline --manifest-path clients/Cargo.toml -p freefall-linux -p freefall-client-core --all-targets --features freefall-linux/pipewire -- -D warnings
cargo fmt --manifest-path clients/Cargo.toml --all --check
```

The commands passed. Outputs are in `baseline-test-result.txt` and `patched-test-result.txt`. Fetch the locked dependencies first if you lack an offline cache.

## Repeat the real desktop task

Build each revision with `cargo build --locked --manifest-path clients/Cargo.toml -p freefall-linux` and keep both binaries. Run from a fresh scratch directory containing the scripts in `reproduce/`. The desktop harness requires Xvfb, GNOME Text Editor, AT-SPI with the Python GI bindings, GStreamer with X11/VP8/WebM support, Freefall's Python environment, and a signed-in Codex CLI. Its default Codex path is `/usr/lib/chatgpt/resources/codex`. The Xvfb process needs a private mount namespace for its scratch directory. It does not replace the system's desktop.

```sh
mkdir -m 700 private-tmp
dbus-run-session -- bash desktop.sh "$PWD" /path/to/pr-checkout \
  /path/to/main/freefall-linux /path/to/pr/freefall-linux /path/to/venv/bin/python
```

For each phase the harness starts the client with `--mode dry-run --private pid:<editor> --yes --seconds 180` and the request above. The candidate also receives `--window-title` with the exact contribution guide title returned by AT-SPI. The real planner can phrase its answer differently on another run.
