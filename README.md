# Convert Offline F-Droid repository

[Türkçe](README.tr.md) · [Add the signed repository](https://fdroid.link/#https://cross-blip.github.io/convert-offline-fdroid/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD) · [QR code](https://cross-blip.github.io/convert-offline-fdroid/repo/index.png)

Search for **Convert Offline Native** after refreshing F-Droid. It runs on Android 9 and later, supports ARMv7, ARM64 and x86_64, and works offline. **Convert Offline** is the classic WebView edition. The packages install separately. GitHub and F-Droid distribute the same developer-signed APK for each edition.

## Add manually

Open **Settings → Repositories → +** in F-Droid and paste the address below.

```text
https://cross-blip.github.io/convert-offline-fdroid/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD
```

## Publishing a version

1. Extract `catalog.zip` into a private working directory, copy `repository.yml` to `config.yml` there, and restore the APKs listed in the signed catalog to its `repo/` folder. The app release tags are `native-v<version>` and `v<version>`.
2. Place the new signed APK in `repo/<applicationId>_<versionCode>.apk`. Update the corresponding file under `metadata/` and its localized descriptions.
3. Set `FDROID_REPO_KEYSTORE` and `FDROID_REPO_PASSWORD` locally. From the private directory run `fdroid update --pretty`, then run `python3 catalog.py pack /path/to/private-directory` from this checkout.
4. Commit the updated catalog to `main`. GitHub Actions verifies its signature, downloads the release APKs, checks their digests and sizes, and publishes them to the download mirror. Pages serves the signed index at the existing address. F-Droid can fetch the large native APK from the mirror listed in that index.

[App source and releases](https://github.com/cross-blip/convert-offline-android)
