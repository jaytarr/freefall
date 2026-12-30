#!/usr/bin/env bash
set -euo pipefail
lab=$1
root=$2
base=$3
patched=$4
python=$5
export XDG_RUNTIME_DIR="$lab/runtime" XDG_CONFIG_HOME="$lab/config" XDG_DATA_HOME="$lab/app-data" XDG_CACHE_HOME="$lab/cache" XDG_STATE_HOME="$lab/state"
export TMPDIR="$lab/tmp"
mkdir -m 700 -p "$XDG_RUNTIME_DIR" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME" "$XDG_CACHE_HOME" "$XDG_STATE_HOME" "$TMPDIR"
export FREEFALL_DATA_DIR="$lab/freefall" FREEFALL_MAX_TURNS=3 FREEFALL_MAX_SECONDS=180
export GTK_A11Y=atspi NO_AT_BRIDGE=0 GDK_BACKEND=x11 GTK_USE_PORTAL=0 GIO_USE_VFS=local GSETTINGS_BACKEND=memory XDG_SESSION_TYPE=x11
export PYTHONPATH="$root/src" FREEFALL_CODEX_BIN=/usr/lib/chatgpt/resources/codex
unset FREEFALL_OWNER_TOKEN FREEFALL_OWNER_BRAIN WAYLAND_DISPLAY WAYLAND_SOCKET XAUTHORITY
pids=()
cleanup() {
    for ((i=${#pids[@]}-1;i>=0;i--)); do kill "${pids[i]}" 2>/dev/null || true; done
    wait || true
}
trap cleanup EXIT
unshare --user --map-root-user --mount --propagation private bash -c '
    mount --bind "$1" /tmp
    mkdir -m 1777 -p /tmp/.X11-unix
    exec Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp
' bash "$lab/private-tmp" 3>"$lab/display" >"$lab/xvfb.log" 2>&1 &
pids+=("$!")
for _ in {1..100}; do [[ -s "$lab/display" ]] && break; sleep .05; done
read -r display < "$lab/display"
export DISPLAY=:$display
dbus-update-activation-environment DISPLAY XDG_RUNTIME_DIR XDG_CONFIG_HOME XDG_DATA_HOME XDG_CACHE_HOME XDG_STATE_HOME GTK_A11Y GTK_USE_PORTAL GDK_BACKEND TMPDIR
/usr/libexec/at-spi-bus-launcher --launch-immediately >"$lab/atspi.log" 2>&1 &
pids+=("$!")
documents="$(mktemp -d "/run/user/$(id -u)/freefall-demo.XXXXXXXX")"
git -C "$root" show 548a009:CONTRIBUTING.md >"$documents/CONTRIBUTING.md"
git -C "$root" show 548a009:SECURITY.md >"$documents/SECURITY.md"
gnome-text-editor --ignore-session "$documents/CONTRIBUTING.md" >"$lab/editor.log" 2>&1 &
pids+=("$!")
for _ in {1..60}; do if xwininfo -root -tree | grep -q 'CONTRIBUTING.md'; then break; fi; sleep .1; done
gnome-text-editor --new-window "$documents/SECURITY.md" >>"$lab/editor.log" 2>&1
for _ in {1..60}; do if xwininfo -root -tree | grep -q 'SECURITY.md'; then break; fi; sleep .1; done
target_pid=$("$python" "$lab/arrange.py")
printf '%s\n' "$target_pid" >"$lab/editor.pid"
for _ in {1..40}; do
    if /usr/bin/python3 "$lab/titles.py" "$target_pid" >"$lab/window-title" 2>"$lab/titles.log"; then break; fi
    sleep .2
done
test -s "$lab/window-title" || { cat "$lab/titles.log"; exit 1; }
port=$("$python" -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1])')
# Keep Codex sign-in storage available to the real planner. The desktop and Freefall data directories are isolated.
"$python" -m freefall.cli serve --host 127.0.0.1 --port "$port" --config "$lab/empty.toml" --provider chatgpt: --decider local --only-named-hosted --runs-dir "$lab/runs" >"$lab/brain.log" 2>&1 &
pids+=("$!")
for _ in {1..80}; do
    if "$python" -c 'import socket, sys; socket.create_connection(("127.0.0.1", int(sys.argv[1])), .3).close()' "$port" 2>/dev/null; then touch "$lab/brain-ready"; break; fi
    kill -0 "${pids[-1]}"; sleep .1
done
test -f "$lab/brain-ready"
"$python" "$lab/relay.py" "$lab/relay-port" "ws://127.0.0.1:$port/v1/session" "$lab/wire.jsonl" >"$lab/relay.log" 2>&1 &
pids+=("$!")
for _ in {1..70}; do [[ -s "$lab/relay-port" ]] && break; sleep .05; done
relay_port=$(cat "$lab/relay-port")
/usr/bin/python3 "$lab/dashboard.py" "$lab" >"$lab/dashboard.log" 2>&1 &
pids+=("$!")
gst-launch-1.0 -q -e ximagesrc use-damage=false show-pointer=false ! video/x-raw,framerate=10/1 ! videoconvert ! vp8enc deadline=1 target-bitrate=800000 ! webmmux ! filesink location="$lab/desktop-demo.webm" >"$lab/recording.log" 2>&1 &
recorder=$!
pids+=("$recorder")
task="I’m reviewing the Freefall contribution guide. For my review notes, list the filenames of the Freefall project documents visible in this Private session. Give only filenames you can see. Read only. Do not open, edit, or save anything."
for kind in before after; do
    "$python" "$lab/arrange.py" >/dev/null
    if [[ $kind = before ]]; then
        exe="$base"
        args=()
        label="Before · upstream main"
        scope='Application scope: --private pid:<editor>'
    else
        exe="$patched"
        args=(--window-title "$(<"$lab/window-title")")
        label="After · PR #2868 candidate"
        scope='Window scope: --private pid:<editor> --window-title <contribution guide window>'
    fi
    printf '%s\n%s\n%s\n' "$label" "$scope" "Asking the real Freefall planner which documents it can read…" >"$lab/stage"
    printf '{"phase":"%s"}\n' "$kind" >>"$lab/wire.jsonl"
    status=0
    timeout 195s env -u HOME -u USERPROFILE "$exe" --brain "ws://127.0.0.1:$relay_port/v1/session" --private "pid:$target_pid" "${args[@]}" --text "$task" --mode dry-run --yes --seconds 180 >"$lab/$kind.log" 2>&1 || status=$?
    echo "$status" >"$lab/$kind.exit"
    # Show the actual client transcript in the recording, without machine paths or endpoint details.
    "$python" "$lab/summarize.py" "$lab" "$kind" "$label" "$scope"
    test "$status" -eq 0
    sleep 6
done
kill -INT "$recorder"
wait "$recorder"
