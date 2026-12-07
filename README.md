# Convert Offline F-Droid repository

[Türkçe](README.tr.md) · [Add the signed repository](https://fdroid.link/#https://github.com/cross-blip/convert-offline-fdroid/releases/download/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD) · [QR code](https://cross-blip.github.io/convert-offline-fdroid/repo/index.png)

Search for **Convert Offline Native** after refreshing F-Droid. It runs on Android 9 and later, supports ARMv7, ARM64 and x86_64, and works offline. **Convert Offline** is the classic WebView edition. The packages install separately. GitHub and F-Droid distribute the same developer-signed APKs.

From Native 0.13 onward, the signed catalog provides separate ARMv7, ARM64 and x86_64 APKs, plus Universal. After refreshing the repository, your client can select the smaller APK for your device. If you already have Native 0.12, update in place rather than uninstalling it.

## Add manually

Open **Settings → Repositories → +** in F-Droid and paste the address below.

```text
https://github.com/cross-blip/convert-offline-fdroid/releases/download/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD
```

If Convert Offline is already listed at the GitHub Pages address, edit that repository and replace its URL with the one above. Refresh the repository before downloading. The signing fingerprint stays the same.

## Publishing a version

1. Extract `catalog.zip` into a private working directory, copy `repository.yml` to `config.yml` there, and restore the APKs listed in the signed catalog to its `repo/` folder. The app release tags are `native-v<version>` and `v<version>`.
2. Place each new signed APK in `repo/<applicationId>_<versionCode>.apk`. Update the corresponding file under `metadata/` and its localized descriptions.
3. Set `FDROID_REPO_KEYSTORE` and `FDROID_REPO_PASSWORD` locally. From the private directory run `fdroid update --pretty`, then run `python3 catalog.py pack /path/to/private-directory` from this checkout.
4. Commit the updated catalog to `main`. GitHub Actions verifies its signature, downloads the release APKs, checks their digests and sizes, and publishes them to the download mirror. The release download address serves both the signed indexes and the APKs. GitHub Pages serves the installation page and QR code.

[App source and releases](https://github.com/cross-blip/convert-offline-android)

Native releases are checked every two hours. Actions checks the GitHub asset digest, Android package, version and developer signature before signing the repository index. Configure `FDROID_KEYSTORE_B64` and `FDROID_REPO_PASSWORD` in this repository.

On Linux, create a fine-grained token for these two repositories with Secrets write access and run `bash configure-signing.sh native.p12 native-password.txt fdroid.p12 fdroid-password.txt` with the paths to the four private files. The script checks both certificate fingerprints before storing the keys in their respective repositories.

Native 0.12 and later use a new signing certificate. Once the new release is available, remove Native 0.11 or earlier and install again. Android removes app settings when the old app is uninstalled.
