#!/usr/bin/env bash
set -euo pipefail
directory=$1
baseline=$2
patched=$3
python=$4
baseline_test=$5
patched_test=$6
pids=()
cleanup() {
    for p in "${pids[@]}"; do kill "$p" 2>/dev/null || true; done
    wait || true
}
trap cleanup EXIT
Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp 3>"$directory/display" >"$directory/xvfb.log" 2>&1 &
pids+=("$!")
for _ in {1..100}; do [[ -s "$directory/display" ]] && break; sleep .05; done
read -r display < "$directory/display"
export DISPLAY=:$display GTK_A11Y=atspi NO_AT_BRIDGE=0 GDK_BACKEND=x11 GIO_USE_VFS=local
atspi_launcher=/usr/libexec/at-spi-bus-launcher
"$atspi_launcher" --launch-immediately >"$directory/atspi.log" 2>&1 &
pids+=("$!")
/usr/bin/python3 "$directory/dashboard.py" "$directory" >"$directory/dashboard.log" 2>&1 &
pids+=("$!")
/usr/bin/python3 "$directory/fixture.py" "$directory" >"$directory/fixture.log" 2>&1 &
fixture_pid=$!
pids+=("$fixture_pid")
for _ in {1..100}; do [[ -f "$directory/fixture-ready" ]] && break; sleep .05; done
test -f "$directory/fixture-ready"
gst-launch-1.0 -q -e ximagesrc use-damage=false show-pointer=false   ! video/x-raw,framerate=12/1 ! videoconvert ! vp8enc deadline=1 target-bitrate=900000   ! webmmux ! filesink location="$directory/window-scope-demo.webm" >"$directory/recording.log" 2>&1 &
recorder=$!
pids+=("$recorder")
"$python" "$directory/compare.py" "$directory" "$baseline" "$patched" "$fixture_pid" "$baseline_test" "$patched_test"
kill -INT "$recorder"
wait "$recorder"
