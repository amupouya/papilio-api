<div align="center" dir="rtl">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/amupouya/papilio-api/main/assets/logo-dark.webp">
    <img src="https://raw.githubusercontent.com/amupouya/papilio-api/main/assets/logo-light.webp" width="540" alt="Papilio API">
  </picture>
  <h1>Papilio API</h1>
  <p>ابزارهای تایپ‌دار HTTP برای برنامه‌های ماژولار پایتون، بر پایهٔ FastAPI و Litestar</p>
  <p>بر پایهٔ <a href="https://fastapi.tiangolo.com/">FastAPI</a> و <a href="https://litestar.dev/">Litestar</a></p>
  <p>
    <a href="https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md"><img alt="نسخهٔ مخزن 0.2.1" src="https://img.shields.io/badge/version-0.2.1-A600E8"></a>
    <a href="https://pypi.org/project/papilio-api/"><img alt="نسخهٔ منتشرشده در PyPI" src="https://img.shields.io/pypi/v/papilio-api?color=A600E8"></a>
    <a href="https://github.com/amupouya/papilio-api/actions/workflows/ci.yml"><img alt="وضعیت CI روی main" src="https://github.com/amupouya/papilio-api/actions/workflows/ci.yml/badge.svg?branch=main&amp;event=push"></a>
    <a href="https://t.me/papilio_framework"><img alt="کانال تلگرام Papilio" src="https://img.shields.io/badge/Telegram-Papilio-26A5E4?logo=telegram&amp;logoColor=white"></a>
    <a href="https://pypi.org/project/papilio-api/"><img alt="پایتون 3.11–3.14" src="https://img.shields.io/badge/Python-3.11%E2%80%933.14-3776AB?logo=python&amp;logoColor=white"></a>
    <a href="https://github.com/amupouya/papilio-api/blob/main/LICENSE"><img alt="مجوز MIT" src="https://img.shields.io/badge/license-MIT-7C3AED"></a>
  </p>
  <p>
    <a href="https://github.com/amupouya/papilio-api/blob/main/docs/README.md">مستندات</a> ·
    <a href="https://github.com/amupouya/papilio-api/releases">انتشارها</a> ·
    <a href="https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md">تغییرات</a> ·
    <a href="https://github.com/amupouya/papilio-api/blob/main/README.md">English</a>
  </p>
</div>

<div dir="rtl">

با Papilio API کنترلرهای هر قابلیت، ورودی‌ها و پاسخ‌هایشان را در ماژول
خودشان تعریف کنید. کنترلرها هنگام راه‌اندازی برنامه ثبت می‌شوند و مسیریابی،
نوع‌های درخواست و چرخهٔ عمر مطابق فریمورک انتخابی هستند.

## نصب و اجرا

یکی از دو مسیر را در محیط پایتون ۳٫۱۱ تا ۳٫۱۴ انتخاب کنید.

**FastAPI**

```bash
python -m pip install 'papilio-api[fastapi]' uvicorn
```

در [راهنمای شروع FastAPI](https://github.com/amupouya/papilio-api/blob/main/docs/fastapi/README.md)
کنترلر گزارش‌ها را ثبت کنید و یک درخواست GET، یک درخواست HTTP QUERY و
پاسخ خطای Problem Details را امتحان کنید.

**Litestar**

```bash
python -m pip install 'papilio-api[litestar]' uvicorn
```

در [راهنمای شروع Litestar](https://github.com/amupouya/papilio-api/blob/main/docs/litestar/README.md)
یک کنترلر بومی ثبت کنید، پارامتر مسیر را اعتبارسنجی کنید و پاسخ موفق و خطا را ببینید.

## قابلیت‌ها

| بخش | ابزارها |
| --- | --- |
| کنترلر و اعتبارسنجی | کنترلرهای ماژولار، پارامترهای تایپ‌دار بومی و نوع‌های اعتبارسنجی Pydantic و msgspec با نصب مستقل |
| [فرادادهٔ جست‌وجو](docs/search.md) | گزینه‌های انتخاب، بازه‌ها و مرتب‌سازی برای dataclass، Pydantic و msgspec |
| پاسخ و خطا | نتیجه، موفقیت جزئی و صفحه‌بندیِ تایپ‌دار با dataclass، Pydantic و msgspec، و پاسخ خطا در قالب JSON یکدست یا Problem Details |
| لیست و رفتار HTTP | صفحه‌بندی شماره‌ای، لینک‌های cursor رمزنگاری‌شده، ETag، هدرهای deprecation و sunset و خواندن فایل آپلودی به‌صورت قطعه‌ای |
| اتصال به فریمورک | Dishka اختیاری، شناسهٔ درخواست، ابزارهای بومی تست و امنیت، CLI پاپیلیو برای FastAPI، محدودیت نرخ و لاگ زمان درخواست در FastAPI و OpenTelemetry اختیاری در Litestar |

[مستندات](https://github.com/amupouya/papilio-api/blob/main/docs/README.md)
جزئیات قابلیت‌ها و مسیر نصب هر فریمورک را پوشش می‌دهند.

## مشارکت و مجوز

فرمان‌های بررسی پکیج در [راهنمای مشارکت](https://github.com/amupouya/papilio-api/blob/main/CONTRIBUTING.md)
و جزئیات نسخه‌ها در [تاریخچهٔ تغییرات](https://github.com/amupouya/papilio-api/blob/main/CHANGELOG.md) آمده‌اند.

Papilio API با [مجوز MIT](https://github.com/amupouya/papilio-api/blob/main/LICENSE) منتشر می‌شود.

</div>
