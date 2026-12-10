#!/usr/bin/env bash
set -euo pipefail

apk_path="$1"

configure_package_verifier() {
  adb shell settings put global package_verifier_enable 0 || true
  adb shell settings put global verifier_verify_adb_installs 0 || true
  adb shell settings put global package_verifier_user_consent -1 || true
  # API 35 can otherwise wait for an emulator verifier service that is not
  # provisioned in the headless image, failing a valid local APK install.
  adb shell settings put global verifier_timeout 0 || true
  adb shell settings put global verifier_default_response 1 || true
}

recover_emulator_transport() {
  echo "Recovering transient Android emulator/ADB transport failure." >&2
  adb reconnect offline >/dev/null 2>&1 || true
  adb wait-for-device
  for boot_attempt in $(seq 1 90); do
    if [ "$(adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\\r')" = "1" ]; then
      configure_package_verifier
      return 0
    fi
    sleep 2
  done
  echo "Android emulator did not return to the boot-completed state." >&2
  return 1
}

install_apk() {
  local output=""
  local status=0

  for attempt in $(seq 1 5); do
    configure_package_verifier
    if output="$(python3 -c 'import subprocess,sys; p=subprocess.run(sys.argv[2:], timeout=int(sys.argv[1]), text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); print(p.stdout, end=""); sys.exit(p.returncode)' 180 adb install -r "$apk_path" 2>&1)"; then
      printf '%s' "$output"
      return 0
    else
      status=$?
      printf '%s\\n' "$output"
      if [[ "$output" == *"INSTALL_FAILED_VERIFICATION_FAILURE"* ]]; then
        echo "APK integrity verification timed out on install attempt $attempt; resetting verifier settings and retrying." >&2
        sleep 3
        continue
      fi
      if [[ "$output" == *"Broken pipe"* || "$output" == *"device offline"* || "$output" == *"no devices/emulators found"* || "$output" == *"device not found"* || "$output" == *"closed"* ]]; then
        recover_emulator_transport || return "$status"
        continue
      fi
      return "$status"
    fi
  done

  echo "APK installation failed after five attempts." >&2
  return "$status"
}

install_apk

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
