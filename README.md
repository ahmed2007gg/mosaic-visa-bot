# 🔔 Mosaic Visa Appointment Monitor Bot

بوت تلقرام لمراقبة مواعيد فيزا تركيا من موقع Mosaic Visa وإرسال تنبيهات فورية عند توفر مواعيد جديدة.

## ✨ المميزات

- مراقبة تلقائية كل دقيقتين لمركزي **الجزائر العاصمة** و **وهران**
- إرسال تنبيهات فورية في الخاص والقروب عند توفر مواعيد
- أزرار تفاعلية لفحص المواعيد يدوياً
- عرض آخر توفر للمواعيد
- لا يرسل رسائل إلا عند توفر مواعيد فعلية

## 🔧 المتغيرات المطلوبة (Environment Variables)

| المتغير | الوصف |
|---------|-------|
| `BOT_TOKEN` | توكن البوت من @BotFather |
| `PRIVATE_CHAT_ID` | Chat ID للرسائل الخاصة |
| `GROUP_CHAT_ID` | Chat ID للقروب |
| `CHECK_INTERVAL` | مدة الفحص بالثواني (افتراضي: 120) |

## 🚀 تشغيل البوت مجاناً 24/7

### الطريقة 1: Koyeb (مجاني - الأفضل)

1. سجل حساب مجاني في [koyeb.com](https://www.koyeb.com)
2. اضغط **Create App** > **GitHub**
3. اربط حسابك GitHub واختر هذا المستودع `mosaic-visa-bot`
4. في **Builder**: اختر **Dockerfile**
5. في **Environment Variables** أضف:
   - `BOT_TOKEN` = توكن البوت
   - `PRIVATE_CHAT_ID` = 8499305437
   - `GROUP_CHAT_ID` = -1003680423989
6. في **Instance Type**: اختر **Free** (nano)
7. اضغط **Deploy**

### الطريقة 2: Render (مجاني)

1. سجل حساب في [render.com](https://render.com)
2. اضغط **New** > **Background Worker**
3. اربط حسابك GitHub واختر هذا المستودع
4. الإعدادات:
   - **Environment**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `python mosaic_visa_bot.py`
5. أضف Environment Variables (نفس اللي فوق)
6. اختر **Free Plan**
7. اضغط **Create Background Worker**

### الطريقة 3: Railway (مجاني جزئياً)

1. سجل في [railway.app](https://railway.app)
2. **New Project** > **Deploy from GitHub**
3. اختر المستودع
4. أضف المتغيرات في **Variables**
5. يشتغل تلقائياً

## 💻 تشغيل محلي

```bash
# تثبيت المتطلبات
pip install -r requirements.txt

# تعيين المتغيرات
export BOT_TOKEN="your_bot_token"
export PRIVATE_CHAT_ID="8499305437"
export GROUP_CHAT_ID="-1003680423989"

# تشغيل البوت
python mosaic_visa_bot.py
```

## 📱 استخدام البوت

- أرسل `/start` للبوت على تلقرام
- اضغط **🔍 فحص المواعيد** لفحص فوري
- اضغط **📊 آخر توفر للمواعيد** لمعرفة آخر مرة توفرت مواعيد
- البوت يراقب تلقائياً ويرسل تنبيهات فور توفر مواعيد جديدة
