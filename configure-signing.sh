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
check_cert "$1" "$2" release 0283ec2e8fa68d852e4590e4310cd6f412c7d61ddcaf015f968408c42e42c49f
check_cert "$3" "$4" fdroid-repo 48ff9f1cebd7a0351572448b18ee59967b3ed9f37e3783bab593a29289a137fd
if [[ -z ${GH_TOKEN:-} ]]; then
    read -rsp 'GitHub fine-grained token: ' GH_TOKEN
    printf '\n'
    export GH_TOKEN
fi
[[ -n "$GH_TOKEN" ]]
base64 -w0 "$1" | gh secret set APK_KEYSTORE_B64 --repo "$app"
tr -d '\r\n' < "$2" | gh secret set APK_KEYSTORE_PASSWORD --repo "$app"
base64 -w0 "$3" | gh secret set FDROID_KEYSTORE_B64 --repo "$catalog"
tr -d '\r\n' < "$4" | gh secret set FDROID_REPO_PASSWORD --repo "$catalog"
