#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
# 自定义应用图标以 base64 JPEG 随仓库分发，构建时还原成 1024x1024 的 PNG 再交给 actool。
if [ -f brand/AppIcon.jpg.b64 ]; then
  openssl base64 -d -A -in brand/AppIcon.jpg.b64 -out build/AppIcon-src.jpg
  sips -s format png build/AppIcon-src.jpg --out Assets.xcassets/AppIcon.appiconset/MusicDock.png >/dev/null
fi
# 顶栏高清品牌图同样以 base64 PNG 分发，避免在仓库里提交二进制文件。
if [ -f brand/Brand.png.b64 ]; then
  mkdir -p Assets.xcassets/Brand.imageset
  openssl base64 -d -A -in brand/Brand.png.b64 -out Assets.xcassets/Brand.imageset/Brand.png
fi
VERSION="$(sed -n 's/.*MARKETING_VERSION = \([^;]*\);.*/\1/p' MusicDock.xcodeproj/project.pbxproj | head -n 1)"
VERSION="${VERSION:-0.0.0}"

echo "== 1/3 核心测试 =="
xcrun swiftc -swift-version 5 -parse-as-library Sources.swift Account.swift ../tests/CoreTests.swift -o build/CoreTests
./build/CoreTests

echo "== 2/3 iOS 模拟器版（未签名，仅供模拟器） =="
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

echo "== 3/3 iOS 真机版（未签名 .ipa，自备证书签名后安装） =="
xcodebuild -project MusicDock.xcodeproj -scheme MusicDock -configuration Release \
  -sdk iphoneos -destination 'generic/platform=iOS' -derivedDataPath build/DerivedData-device \
  CODE_SIGNING_ALLOWED=NO CODE_SIGNING_REQUIRED=NO CODE_SIGN_IDENTITY="" build
devapp=build/DerivedData-device/Build/Products/Release-iphoneos/MusicDock.app
test -f "$devapp/MusicDock"
rm -rf build/ipa
mkdir -p build/ipa/Payload
cp -R "$devapp" build/ipa/Payload/MusicDock.app
IPA="build/MusicDock-${VERSION}-iOS-unsigned.ipa"
rm -f "$IPA"
IPA_ABS="$(pwd)/$IPA"
(cd build/ipa && zip -qry "$IPA_ABS" Payload)
du -sh "$devapp" "$IPA"
