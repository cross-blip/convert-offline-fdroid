# Convert Offline F-Droid deposu

[English](README.md) · [İmzalı depoyu F-Droid’e ekle](https://fdroid.link/#https://github.com/cross-blip/convert-offline-fdroid/releases/download/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD) · [QR kodu](https://cross-blip.github.io/convert-offline-fdroid/repo/index.png)

Depoları yeniledikten sonra **Convert Offline Native** uygulamasını ara. Android 9 ve üzerindeki ARMv7, ARM64 ve x86_64 cihazlarda çevrimdışı çalışır. **Convert Offline** önceki WebView sürümüdür. İki uygulama ayrı kurulabilir. Her sürümün APK’sı GitHub ve F-Droid’de aynı geliştirici imzasını taşır.

Native 0.13 ve sonrasında imzalı katalogda ARMv7, ARM64 ve x86_64 için ayrı APK’lar ile Universal paket bulunur. Depoyu yenilediğinde istemci cihazına uygun küçük APK’yı seçebilir. Native 0.12 kuruluysa uygulamayı kaldırmak yerine güncelle.

## Elle ekleme

F-Droid’de **Ayarlar → Depolar → +** menüsünü aç ve aşağıdaki adresi yapıştır.

```text
https://github.com/cross-blip/convert-offline-fdroid/releases/download/repo?fingerprint=48FF9F1CEBD7A0351572448B18EE59967B3ED9F37E3783BAB593A29289A137FD
```

Convert Offline daha önce GitHub Pages adresiyle eklendiyse uygulamadaki depo ayarlarından adresi yukarıdakiyle değiştir. İndirmeden önce depoyu yenile. İmza parmak izi aynıdır.

## Sürüm yayımlama

1. Özel bir çalışma dizinine `catalog.zip` dosyasını aç, `repository.yml` dosyasını oraya `config.yml` adıyla kopyala ve katalogdaki APK’ları `repo/` altına indir. Native etiketleri `native-v<sürüm>`, klasik sürüm etiketleri `v<sürüm>` biçimindedir.
2. Her yeni imzalı APK’yı `repo/<paketKimliği>_<sürümKodu>.apk` olarak ekle. İlgili `metadata/` dosyasındaki sürümü ve dil açıklamalarını güncelle.
3. Yerel ortamda `FDROID_REPO_KEYSTORE` ve `FDROID_REPO_PASSWORD` değerlerini ayarla. Özel dizinde `fdroid update --pretty`, ardından kaynak deposunda `python3 catalog.py pack /özel/dizin` komutunu çalıştır.
4. Güncel kataloğu `main` dalına gönder. GitHub Actions katalog imzasını, APK özetlerini ve boyutlarını doğrular. İmzalı katalog ve APK’lar aynı GitHub indirme adresinden sunulur. GitHub Pages kurulum sayfasını ve QR kodunu gösterir.

[Uygulamanın kaynak kodu ve sürümleri](https://github.com/cross-blip/convert-offline-android)

Native sürümleri iki saatte bir kontrol edilir. GitHub Actions, APK özetini, paket adını, sürümünü ve geliştirici imzasını doğruladıktan sonra depo kataloğunu imzalar. Bu depodaki imzalama ayarları `FDROID_KEYSTORE_B64` ve `FDROID_REPO_PASSWORD` adlarını kullanır.

Linux’ta bir kez kurmak için iki depoyla sınırlı, Secrets yazma iznine sahip bir GitHub erişim belirteci oluşturup `bash configure-signing.sh native.p12 native-parola.txt fdroid.p12 fdroid-parola.txt` komutuna kendi dosya yollarını ver. Betik iki sertifikayı da kontrol eder ve her anahtarı ilgili depoya kaydeder.

Native 0.12 ve sonraki sürümler yeni imza sertifikasını kullanır. Yeni sürüm yayımlandığında Native 0.11 veya daha eski sürümü kaldırıp yeniden kur. Android, kaldırma sırasında uygulama ayarlarını siler.
