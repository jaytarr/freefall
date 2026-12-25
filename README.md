# Freefall PR #2868 evidence

The video records an isolated Xvfb display with two GTK windows in one process. A scripted brain listening only on loopback captures the accessibility element names that Freefall actually sends. It requests one activation from the patched client and checks both windows' results. The baseline observation sends no action.

- `window-scope-demo.webm` shows main exposing both controls and the PR exposing and activating only the selected control.
- `demo-result.txt` preserves the relevant protocol observations.
- `baseline-regression.patch` adds the sibling-exclusion assertion to the existing fake AT-SPI bus in main. Main does not have the new window-specific constructor, so the baseline runs the application-scoped reader on the same inputs.
- `baseline-result.txt` and `patched-result.txt` contain the relevant Rust test output.

## Test the baseline

In a disposable checkout of Freefall main at `a85dec96ac00fbbd59b36a1f308a3b57c9a1c16a`:

```sh
git apply "/path/to/evidence/baseline-regression.patch"
cargo test --locked --manifest-path clients/Cargo.toml -p freefall-linux --lib baseline_window_scope_excludes_a_same_process_sibling
```

The assertion fails because the sibling control reaches the element table.

## Test the pull request

In a checkout of `72dfbbb09c13b33cfdd8a1f7a55794113eaad652`:

```sh
cargo test --locked --manifest-path clients/Cargo.toml -p freefall-linux -p freefall-client-core --features freefall-linux/pipewire
cargo clippy --locked --manifest-path clients/Cargo.toml -p freefall-linux -p freefall-client-core --all-targets --features freefall-linux/pipewire -- -D warnings
cargo fmt --manifest-path clients/Cargo.toml --all --check
```

The `window_scope_excludes_a_same_process_sibling_and_expires_on_close` unit test passes, as do the separate consent and argument parsing regressions.

## Re-record the fixture

Build `freefall-linux` from each revision using `cargo build --locked --manifest-path clients/Cargo.toml -p freefall-linux`, and keep the two binaries. The demo needs Xvfb, GTK 3 with PyGObject, AT-SPI, GStreamer with the X11 capture, VP8 and WebM elements, and a Python environment with Pillow and websockets.

Copy the demo scripts and the two result files to a scratch directory. From there run:

```sh
env -u WAYLAND_DISPLAY -u WAYLAND_SOCKET -u XDG_SESSION_TYPE \
  dbus-run-session -- bash ./record.sh "$PWD" /path/to/main/freefall-linux \
  /path/to/pr/freefall-linux /path/to/venv/bin/python \
  "$PWD/baseline-result.txt" "$PWD/patched-result.txt"
```
