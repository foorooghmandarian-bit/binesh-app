# بینش

سایتِ «بینش»: مشکلت رو با صدای خودت بگو یا بنویس؛ اول تحلیل میشه، بعد خودت انتخاب می‌کنی: راه‌حل، درمان یا مشاوره.

- سایت: https://foorooghmandarian-bit.github.io/binesh-app/
- صفحه‌ی درخواست‌ها (فقط برای فروغمند): https://foorooghmandarian-bit.github.io/binesh-app/#admin

## ساختار

- `index.html` — خودِ سایت
- `config.js` — آدرسِ سرور و کلیدِ عمومیِ Supabase (رمز نیست)
- `supabase/functions/api/index.ts` — سرور: ذخیره‌ی ماجراها و فرم‌ها، ذخیره‌ی خصوصیِ صداها، تبدیلِ صدا به متن با ElevenLabs، تحلیل و تمرین با Claude
- `supabase/migrations/001_init.sql` — جدول‌های دیتابیس
- `fonts/` — فونتِ وزیرمتن (مجوز OFL)

## رمزهای سرور

تو Supabase، بخشِ Edge Functions → Secrets:

- `ANTHROPIC_API_KEY` — برای تحلیل، راه‌حل و مشاوره
- `ELEVENLABS_API_KEY` — برای تبدیلِ صدا به متن
- `ADMIN_KEY` — رمزی که خودت برای صفحه‌ی درخواست‌ها انتخاب می‌کنی

اختیاری: `DAILY_AI_PER_DEVICE` (پیش‌فرض ۱۵)، `DAILY_AI_TOTAL` (۵۰۰)، `DAILY_VOICE_PER_DEVICE` (۲۵)، `DAILY_VOICE_TOTAL` (۳۰۰)، `CLAUDE_MODEL` (پیش‌فرض `claude-sonnet-5-5`).
