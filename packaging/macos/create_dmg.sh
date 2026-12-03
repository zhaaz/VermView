#!/usr/bin/env bash
set -euo pipefail

version="${1:-0.1.0}"
app_path="dist/VermView.app"
stage_path="build/macos-dmg"
output_path="dist/VermView-${version}.dmg"

if [[ "$(uname -s)" != "Darwin" ]]; then
  echo "Der DMG-Build muss unter macOS ausgeführt werden." >&2
  exit 1
fi
if [[ ! -d "${app_path}" ]]; then
  echo "${app_path} fehlt. Zuerst PyInstaller ausführen." >&2
  exit 1
fi

if [[ -n "${APPLE_SIGN_IDENTITY:-}" ]]; then
  codesign --force --deep --options runtime --timestamp \
    --sign "${APPLE_SIGN_IDENTITY}" "${app_path}"
  codesign --verify --deep --strict --verbose=2 "${app_path}"
fi

rm -rf "${stage_path}"
mkdir -p "${stage_path}"
cp -R "${app_path}" "${stage_path}/VermView.app"
ln -s /Applications "${stage_path}/Applications"
rm -f "${output_path}"
hdiutil create -volname "VermView" -srcfolder "${stage_path}" \
  -ov -format UDZO "${output_path}"

if [[ -n "${APPLE_NOTARY_PROFILE:-}" ]]; then
  xcrun notarytool submit "${output_path}" \
    --keychain-profile "${APPLE_NOTARY_PROFILE}" --wait
  xcrun stapler staple "${output_path}"
fi

echo "Erstellt: ${output_path}"
