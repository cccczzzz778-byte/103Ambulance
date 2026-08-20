# 103 Brigada — Flutter klient

Bu klient brigada shifokori uchun. Asosiy production tizim PWA sifatida ham mobil qurilmada ishlaydi; Flutter klient esa native GPS va brigada workflow uchun.

## Ishga tushirish

Agar papkada Android/iOS platforma fayllari hali yaratilmagan bo‘lsa:

```bash
flutter create .
flutter pub get
flutter run
```

`flutter create .` mavjud `lib/` fayllarini saqlab, Android/iOS runnerlarni yaratadi.

## Android permission

`android/app/src/main/AndroidManifest.xml` ichiga `<manifest>` ostida qo‘shing:

```xml
<uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_COARSE_LOCATION" />
<uses-permission android:name="android.permission.ACCESS_BACKGROUND_LOCATION" />
<uses-permission android:name="android.permission.INTERNET" />
```

Productionda Android foreground location service konfiguratsiyasi va foydalanuvchiga aniq privacy disclosure qo‘shilishi kerak.

## iOS permission

`ios/Runner/Info.plist` ichiga `NSLocationWhenInUseUsageDescription` va zarurat bo‘lsa background location kalitlarini qo‘shing.

## Offline

Status yuborish internet bo‘lmasa local navbatga tushadi. Keyingi successful `load()` vaqtida queue qayta yuboriladi.
