# Convert Offline için F-Droid deposu

Bu geliştirici deposu Convert Offline Android’in imzalı APK’larını dağıtır. Dosya dönüşümleri cihazda çalışır. Uygulama daha önce GitHub’dan kurulduysa F-Droid aynı imzalı paketi güncelleyebilir. [Uygulamanın kaynak kodu ve sürümleri](https://github.com/cross-blip/convert-offline-android/releases)

## Telefona ekle

F-Droid kurulu telefonda [depoyu F-Droid ile aç](https://fdroid.link/#https://cross-blip.github.io/convert-offline-fdroid/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD). Bilgisayardan [QR kodunu](https://cross-blip.github.io/convert-offline-fdroid/repo/index.png) da okutabilirsin.

Elle eklemek için F-Droid’de **Ayarlar → Depolar → +** yolunu aç. Aşağıdaki adresi parmak iziyle birlikte yapıştır, depoyu ekle ve **Convert Offline** uygulamasını ara.

```text
https://cross-blip.github.io/convert-offline-fdroid/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD
```

## Yeni APK sürümünü yayımla

Depo kataloğu çevrimdışı imzalanır. GitHub Actions, imzalı katalogdaki sürümleri uygulamanın GitHub Releases sayfasından alır ve APK boyutunu ve SHA-256 özetini doğruladıktan sonra Pages üzerinden yayımlar. Bir APK sürümünün F-Droid’de görünmesi için kataloğun da güncellenmesi gerekir.

1. Kendi bilgisayarında Python 3.11+, F-Droid Server (ilk yayın 2.4.6), JDK ve Android Build Tools kur. Bu depoyu klonla. İlk hazırlıkta aşağıdaki komutları çalıştır. Sonraki sürümlerde aynı çalışma dizinini kullanarak önceki APK’ları ve dizin geçmişini koruyabilirsin.

   ```sh
   work="$(mktemp -d)"
   unzip -q catalog.zip -d "$work"
   cp repository.yml "$work/config.yml"
   ```

2. Yayımlamak istediğin imzalı APK’ları çalışma dizininin `repo/` klasörüne koy. Dosyayı `org.offlineconvert.android_<versionCode>.apk` olarak adlandır. GitHub Release etiketinin `v<versionName>`, indirilecek dosyanın `Convert-Offline-<versionName>.apk` olması gerekir. `metadata/org.offlineconvert.android.yml` içinde `CurrentVersion` ve `CurrentVersionCode` değerlerini güncelle.
3. `FDROID_REPO_KEYSTORE` değişkenine depo anahtarının mutlak yolunu ver. `FDROID_REPO_PASSWORD` değişkenini yerel parola dosyandan yükle. Depo anahtarı APK’yı imzalayan anahtardan ayrıdır. Gizli dosyaları kendi cihazında sakla.

   ```sh
   export FDROID_REPO_KEYSTORE="/özel/konum/Convert-Offline-FDroid-depo.p12"
   export FDROID_REPO_PASSWORD="$(cat /özel/konum/Convert-Offline-FDroid-depo-parolasi.txt)"
   (cd "$work" && fdroid update --pretty)
   unset FDROID_REPO_PASSWORD
   python3 catalog.py pack "$work"
   ```

4. Güncellenen `catalog.zip` dosyasını `main` dalına gönder. `Publish F-Droid repository` tamamlandığında yeni APK depodan indirilebilir. Aynı sürümün kaynak arşivi uygulamanın GitHub Releases sayfasında bulunur.
