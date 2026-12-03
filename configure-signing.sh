#!/usr/bin/env bash
# Configure just the four repository secrets using the maintainer's gh session.
set -euo pipefail
if [[ $# != 4 ]]; then
    echo "Usage: bash configure-signing.sh native.p12 native-password.txt fdroid.p12 fdroid-password.txt" >&2
    exit 2
fi
app=cross-blip/convert-offline-android
catalog=cross-blip/convert-offline-fdroid
check_cert() {
    local cert
    cert=$(keytool -exportcert -alias "$3" -keystore "$1" -storepass:file "$2" | sha256sum)
    [[ ${cert%% *} == "$4" ]] || { echo "Unexpected certificate in $1" >&2; exit 1; }
}
check_cert "$1" "$2" test 1c1a47fbafec54a0f4dfc1e5bf6f86abd9f14b88442d69809c764185d6ae3015
check_cert "$3" "$4" fdroid-repo 48ff9f1cebd7a0351572448b18ee59967b3ed9f37e3783bab593a29289a137fd
gh auth status --hostname github.com
base64 -w0 "$1" | gh secret set APK_KEYSTORE_B64 --repo "$app"
gh secret set APK_KEYSTORE_PASSWORD --repo "$app" < "$2"
base64 -w0 "$3" | gh secret set FDROID_KEYSTORE_B64 --repo "$catalog"
gh secret set FDROID_REPO_PASSWORD --repo "$catalog" < "$4"
