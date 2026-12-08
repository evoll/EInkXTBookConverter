#!/usr/bin/env bash
set -euo pipefail

apk_path="$1"
adb shell settings put global package_verifier_enable 0 || true
adb shell settings put global verifier_verify_adb_installs 0 || true
adb shell settings put global package_verifier_user_consent -1 || true
python3 -c 'import subprocess,sys; sys.exit(subprocess.run(sys.argv[2:], timeout=int(sys.argv[1])).returncode)' 180 adb install --no-streaming -r "$apk_path"

for attempt in $(seq 1 3); do
  launch_output="$(python3 -c 'import subprocess,sys; p=subprocess.run(sys.argv[2:], timeout=int(sys.argv[1]), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); print(p.stdout, end=""); sys.exit(p.returncode)' 20 adb shell am start -n com.einkxt.flutter/.MainActivity 2>&1 || true)"
  printf '%s' "$launch_output"
  if [ -n "$launch_output" ]; then
    for process_attempt in $(seq 1 60); do
      if python3 -c 'import subprocess,sys; sys.exit(subprocess.run(sys.argv[2:], timeout=int(sys.argv[1]), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode)' 5 adb shell pidof com.einkxt.flutter; then
        echo "Universal APK installed and application process is running."
        exit 0
      fi
      sleep 1
    done
  fi
  echo "Application launch attempt $attempt did not stabilize; retrying." >&2
  sleep 10
done

echo "Application process did not remain running after launch retries." >&2
python3 -c 'import subprocess,sys; subprocess.run(sys.argv[2:], timeout=int(sys.argv[1]))' 20 adb shell dumpsys activity activities || true
python3 -c 'import subprocess,sys; subprocess.run(sys.argv[2:], timeout=int(sys.argv[1]))' 20 adb logcat -d -t 500 || true
exit 1
