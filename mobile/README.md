# Mobile (Flutter Android)

이 폴더는 Flutter(Android) MVP 앱입니다.

## 준비

- Flutter stable 설치 후 `flutter doctor`가 통과해야 합니다.
- Android Studio + SDK
- Google Sign-In 설정(안드로이드 OAuth Client, SHA-1 등록)

## 실행

```bash
cd mobile
flutter pub get
flutter run
```

## 설정값

`lib/config.dart`에서 아래 값을 설정하세요.
- `backendBaseUrl`: 로컬이면 `http://10.0.2.2:8000`(에뮬레이터) 또는 PC IP
- `googleClientId`: Android OAuth client id

백엔드에서는 `backend/.env`의 `GOOGLE_CLIENT_ID`도 동일하게 설정해야 합니다.

