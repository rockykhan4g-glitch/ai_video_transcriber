# Android wrapper
This wrapper loads your deployed HTTPS web app. Replace the placeholder URL in `capacitor.config.json` with your real deployment URL. Do not embed API keys here.

```bash
npm install
mkdir -p www
# Capacitor needs a webDir directory; create a placeholder index if required.
echo '<!doctype html><html><body>Loading VoxScript...</body></html>' > www/index.html
npx cap add android
npx cap sync android
npx cap open android
```
Build > Build Bundle(s) / APK(s) > Build APK(s) in Android Studio.
