<div dir="rtl">

# از نو | AZNO

از نو؛ نزدیک به خود، نزدیک‌تر به هم. (تا ۲۶ دسامبر ۲۰۲۶ اسمش «بینش» بود؛ آدرس و اسمِ ریپو هنوز همونه.)

مشکلت رو با صدای خودت بگو یا بنویس؛ ذخیره میشه و بعد خودت انتخاب می‌کنی (چند تا با هم هم میشه): **تحلیل**، **راه‌حل**، **احتمالات** یا **درمان**. تحلیل، راه‌حل و احتمالات بر پایه‌ی یه کتابخونه‌ی پژوهشیِ چک‌شده ساخته میشن و کنارِ هر تمرین نوشته تو پژوهش‌ها چقدر جواب داده.

- سایت: https://foorooghmandarian-bit.github.io/binesh-app/
- صفحه‌ی درخواست‌ها (فقط برای فروغمند): https://foorooghmandarian-bit.github.io/binesh-app/#admin
- مدل چطور کار می‌کنه: [MODEL.md](MODEL.md)
- راهنمای هر Claudeی که روی این پروژه کار می‌کنه: [CLAUDE.md](CLAUDE.md)

## ساختار

| مسیر | چیه |
|---|---|
| `index.html`، `config.js`، `fonts/`، `icons/`، `manifest.webmanifest` | خودِ سایت (GitHub Pages)؛ ظاهرش تو بخشِ «The look» فایلِ CLAUDE.md توضیح داده شده |
| `model/library.mjs` | **کتابخونه‌ی پژوهش‌ها و تمرین‌ها**؛ منبعِ اصلیِ دانشِ مدل |
| `model/evidence.mjs` | درصدِ موفقیتِ هر تمرین با پژوهشی که پشتشه |
| `model/library.json` | نسخه‌ی عمومیِ کتابخونه و درصدها؛ خودِ سایت ازش نمی‌خونه، Claude موقعِ تحلیلِ یه ماجرا تو گفتگو عددها رو از این برمی‌داره (ساخته میشه) |
| `src/api.ts` | سرور: شنیدن، فهمیدن، نوشتن، فرم‌ها، محدودیت‌ها |
| `supabase/functions/api/index.ts` | فایلی که روی Supabase میره (ساخته میشه) |
| `supabase/migrations/` | جدول‌ها و تابع‌های دیتابیس |
| `tools/build.mjs` | از `src/api.ts`، `model/library.mjs` و `model/evidence.mjs` فایل‌های ساخته‌شده رو می‌سازه |
| `tools/odds.mjs` | نتیجه‌ی پژوهش‌ها رو به درصد و یه جمله‌ی ساده تبدیل می‌کنه |
| `tools/verify-citations.mjs` | منبع‌های کتابخونه رو با Crossref چک می‌کنه |
| `tools/verify-evidence.mjs` | درصدها رو دوباره تو خودِ مقاله‌ها پیدا می‌کنه |
| `tests/` | تست‌های سرور و مرورگر با سرویس‌های آزمایشی؛ `tests/live.py` خودِ سایتِ واقعی رو با میکروفونِ آزمایشی چک می‌کنه و آخرش همه‌چیزش رو پاک می‌کنه |

## رمزهای سرور

تو Supabase، بخشِ Edge Functions ← Secrets:

- `ANTHROPIC_API_KEY` — برای تحلیل، راه‌حل و احتمالات
- `ELEVENLABS_API_KEY` — برای شنیدنِ صداها (دسترسیِ Speech to Text روشن باشه)
- `ADMIN_KEY` — رمزی که خودت برای صفحه‌ی درخواست‌ها انتخاب می‌کنی

بقیه‌ی تنظیم‌ها (مدل، سقف‌های روزانه) اختیاری‌ان و تو [MODEL.md](MODEL.md) اومدن.

## تغییر دادن

```
node tools/build.mjs            # بعد از هر تغییر تو src/api.ts یا فایل‌های model/*.mjs
tests/serve.sh bg && python3 tests/api_test.py bg && python3 tests/e2e.py
```

بعد `supabase/functions/api/index.ts` رو روی Supabase دیپلوی کن (اسمِ تابع: `api`). سایت با هر push به `main` خودش به‌روز میشه.

فونت‌ها: استعداد (Estedad) برای تیترها، وزیرمتن (Vazirmatn) برای متن‌ها و Manrope برای انگلیسی؛ هر سه با مجوزِ OFL. لوگو از روی حرف‌های استعداد طراحی شده.

</div>
