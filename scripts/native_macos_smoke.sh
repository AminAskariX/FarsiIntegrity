#!/usr/bin/env bash
# Disposable macOS runner. Mount the actual DMG read-only and copy the app.
set -euo pipefail
root=studio/src-tauri/target/release/bundle
work=$(mktemp -d)
mount="$work/mount"
mkdir "$mount"
attached=0
pid=''
cleanup() {
  if [[ -n "$pid" ]]; then
    kill "$pid" 2>/dev/null || true
    wait "$pid" 2>/dev/null || true
  fi
  if [[ "$attached" == 1 ]]; then
    hdiutil detach "$mount" -quiet || hdiutil detach "$mount" -force -quiet || true
  fi
  rm -rf "$work"
}
trap cleanup EXIT
shopt -s nullglob
packages=("$root"/dmg/*.dmg)
[[ ${#packages[@]} == 1 ]]
hdiutil verify "${packages[0]}"
hdiutil attach "${packages[0]}" -readonly -nobrowse -mountpoint "$mount" -quiet
attached=1
apps=("$mount"/*.app)
[[ ${#apps[@]} == 1 ]]
app="$work/FarsiIntegrity Studio.app"
ditto "${apps[0]}" "$app"
hdiutil detach "$mount" -quiet
attached=0
plist="$app/Contents/Info.plist"
[[ "$(/usr/libexec/PlistBuddy -c 'Print :CFBundleIdentifier' "$plist")" == ir.aminaskarix.farsiintegrity ]]
exe=$(/usr/libexec/PlistBuddy -c 'Print :CFBundleExecutable' "$plist")
[[ "$exe" == farsiintegrity-desktop ]]
[[ -x "$app/Contents/MacOS/$exe" ]]
"$app/Contents/MacOS/$exe" > native-macos-startup.log 2>&1 &
pid=$!
# Process startup is not proof of a visible window or functioning WebView IPC.
for ((i=0;i<20;i++)); do
  kill -0 "$pid"
  sleep 0.5
done
kill -0 "$pid"
echo 'Copied native application survived bounded startup interval'
