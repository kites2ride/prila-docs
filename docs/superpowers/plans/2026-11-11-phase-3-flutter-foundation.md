# Phase 3 — Flutter Foundation (both apps)

**Constraints:** prod-only (no flavors), languages EN+TE, app IDs `com.prila.customer` / `com.prila.pilot`, Poppins, minimal modern UI.

## Tasks
- [x] `flutter create` both apps; set display names
- [x] Lock pubspec deps (Riverpod, Dio, go_router, secure storage, maps, etc.)
- [x] core/: theme (ThemeExtension light/dark), network (Dio envelope+refresh), storage, config/bootstrap, router gates, widgets, l10n ARB
- [x] Customer screens: splash → permissions → OTP → home shell gates (update/maintenance)
- [x] Pilot: same auth/gates + KYC onboarding (R2 presign) + under review
- [x] Analytics event writer (REST stub)
- [x] `flutter analyze` both; stop for approval
