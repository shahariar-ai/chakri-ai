# NEEDS_USER (আপনার সিদ্ধান্ত/তথ্য লাগবে)

1. **GitHub remote:** repo-তে কোনো `origin` নেই। GitHub-এ খালি repo বানিয়ে URL দিন, তারপর:
   `git remote add origin <URL>` এবং `git push -u origin main`
   (আমি কিছু বানাতে পারি না কারণ authentication আপনার হাতে।)

2. **Firebase (push notification):** আপনাকে দিতে হবে/করতে হবে:
   - Firebase Console-এ প্রজেক্ট বানান (Project ID আমাকে জানান)
   - Android app যোগ করুন, package name হুবহু: `com.futuretechai.chakriai`
   - `google-services.json` ডাউনলোড করে `mobile_app/android/app/`-এ রাখুন (gitignore করা উচিত; আমি google-services gradle plugin ও `flutterfire configure` তখন সেট করব)
   - Service account JSON (Project settings → Service accounts) ডাউনলোড করে `backend/firebase-service-account.json` বা Render env-এ দিন
   - release keystore-এর SHA-1/SHA-256 Firebase-এ যোগ করুন (KEYSTORE_GUIDE.md দেখে keystore বানানোর পর)
   Firebase ছাড়াই অ্যাপ চলে, শুধু notification কাজ করবে না।

3. **Render URL:** Render deploy-এর পর আসল URL জানান। এখন `api_service.dart`-এ `https://chakri-ai-backend.onrender.com` অনুমান করে বসানো (বা build-এ `--dart-define=API_BASE_URL=...`)।

## টেস্টিংয়ে (৫–৬ জানুয়ারি) পাঠাতে আপনার দিকের বাকি কাজ
1. Neon (ফ্রি Postgres, Singapore) বানিয়ে connection string Render-এ `DATABASE_URL` দিন; Render web service-এ `ANTHROPIC_API_KEY` দিন।
2. keystore বানান (KEYSTORE_GUIDE.md) এবং GitHub -> Settings -> Secrets-এ `KEYSTORE_BASE64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS` দিন (Actions তখন signed .aab বানাবে)।
3. Google Play Developer account ($25), closed testing-এ ১২+ টেস্টার (১৪ দিন), privacy policy URL (GitHub Pages)।
4. Firebase প্রজেক্ট (push লাগলে) — না হলেও অ্যাপ চলে।
