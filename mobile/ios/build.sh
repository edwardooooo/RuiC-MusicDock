#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
# 自定义应用图标以 base64 JPEG 随仓库分发，构建时还原成 1024x1024 的 PNG 再交给 actool。
if [ -f brand/AppIcon.jpg.b64 ]; then
  openssl base64 -d -A -in brand/AppIcon.jpg.b64 -out build/AppIcon-src.jpg
  sips -s format png build/AppIcon-src.jpg --out Assets.xcassets/AppIcon.appiconset/MusicDock.png >/dev/null
fi
VERSION="$(sed -n 's/.*MARKETING_VERSION = \([^;]*\);.*/\1/p' MusicDock.xcodeproj/project.pbxproj | head -n 1)"
VERSION="${VERSION:-0.0.0}"
xcrun swiftc -swift-version 5 -parse-as-library Sources.swift Account.swift ../tests/CoreTests.swift -o build/CoreTests
./build/CoreTests
xcodebuild -project MusicDock.xcodeproj -scheme MusicDock -configuration Release \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath build/DerivedData \
  CODE_SIGNING_ALLOWED=NO build
app=build/DerivedData/Build/Products/Release-iphonesimulator/MusicDock.app
test -f "$app/MusicDock"
test -f "$app/liquid.frag"
test -f "$app/tide.lrc"
test -f "$app/tide.jpg"
test -f "$app/accounts.json"
test -f "$app/account-ui.js"
ZIP="build/MusicDock-${VERSION}-iOS-simulator.zip"
rm -f "$ZIP"
ditto -c -k --keepParent "$app" "$ZIP"
du -sh "$app" "$ZIP"
