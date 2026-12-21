# بینش

سایتِ «بینش»: مشکلت رو با صدای خودت بگو یا بنویس؛ ذخیره میشه و بعد خودت انتخاب می‌کنی (چند تا با هم هم میشه): تحلیل، راه‌حل، احتمالات یا درمان.

- سایت: https://foorooghmandarian-bit.github.io/binesh-app/
- صفحه‌ی درخواست‌ها (فقط برای فروغمند): https://foorooghmandarian-bit.github.io/binesh-app/#admin

## ساختار

- `index.html` — خودِ سایت
- `config.js` — آدرسِ سرور و کلیدِ عمومیِ Supabase (رمز نیست)
- `supabase/functions/api/index.ts` — سرور: ذخیره‌ی ماجراها و فرم‌ها و ذخیره‌ی خصوصیِ صداها. وقتی کاربر تحلیل، راه‌حل یا احتمالات بخواد، صداش پشتِ صحنه با ElevenLabs شنیده میشه (متنش هیچ‌وقت به کاربر نشون داده نمیشه) و نتیجه‌ها با Claude ساخته میشن
- `supabase/migrations/001_init.sql` — جدول‌های دیتابیس
- `fonts/` — فونتِ وزیرمتن (مجوز OFL)

## رمزهای سرور

تو Supabase، بخشِ Edge Functions → Secrets:

- `ANTHROPIC_API_KEY` — برای تحلیل، راه‌حل و احتمالات
- `ELEVENLABS_API_KEY` — برای اینکه صداها شنیده بشن (دسترسیِ Speech to Text روشن باشه)
- `ADMIN_KEY` — رمزی که خودت برای صفحه‌ی درخواست‌ها انتخاب می‌کنی

اختیاری: `DAILY_AI_PER_DEVICE` (پیش‌فرض ۱۵)، `DAILY_AI_TOTAL` (۵۰۰)، `DAILY_VOICE_PER_DEVICE` (۲۵)، `DAILY_VOICE_TOTAL` (۳۰۰)، `CLAUDE_MODEL` (پیش‌فرض `claude-sonnet-5-5`).
