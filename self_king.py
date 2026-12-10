# -*- coding: utf-8 -*-
"""
سلف KING — همه‌چیز دکمه‌ای 😎
ورود به اکانت مستقیم و امن از طریق خود Telethon انجام می‌شه (شماره/کد/رمز رو
فقط همین‌جا، توی همین ترمینال، مستقیم به تلگرام می‌دی — نه به هیچ ربات واسطه‌ای).
یک ربات کمکی (از BotFather) فقط برای رسم دکمه‌های شیشه‌ای رنگی استفاده می‌شه؛
هیچ‌وقت شماره/کد/رمز از اون رد نمی‌شه.

وابستگی‌ها:
    pip install telethon httpx qrcode[pil] pillow gTTS deep-translator yt-dlp

متغیرهای محیطی لازم:
    API_ID, API_HASH   -> از my.telegram.org
    BOT_TOKEN          -> از @BotFather (فقط برای دکمه‌ها)
    AUDD_API_KEY        (اختیاری) -> برای آهنگ‌یاب، از audd.io
"""
import asyncio
import json
import os
import re
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import httpx
from aiohttp import web
from telethon import TelegramClient, events, Button
from telethon.tl.functions.account import UpdateProfileRequest
from telethon.tl.functions.channels import EditBannedRequest
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import ChatBannedRights, MessageEntityCustomEmoji

# ========================= تنظیمات پایه =========================
API_ID = 39785790
API_HASH = "7c14c6f5dc39db3b146d79b07b6ef650"
BOT_TOKEN = "9054924748:AAE0Fz0ptbKcaXbaLagG6CVLNWAmcaTVHz4"
AUDD_API_KEY = os.environ.get("AUDD_API_KEY", "")

client = TelegramClient("king_self", API_ID, API_HASH)
http = httpx.AsyncClient(timeout=60)
BASE = f"https://api.telegram.org/bot{BOT_TOKEN}"

OWNER_ID = None
BOT_USERNAME = None
STATE_FILE = "king_state.json"
TEHRAN_TZ = ZoneInfo("Asia/Tehran")  # ساعت رسمی ایران، مستقل از تایم‌زون سرور


def tehran_now():
    return datetime.now(TEHRAN_TZ)

DEFAULT_STATE = {
    "enabled": True,          # کلید اصلی سلف (مدیریت سلف)
    "download": False,
    "secretary": False,
    "secretary_default": "فعلاً در دسترس نیستم، بعداً جواب می‌دم 🙏",
    "secretary_keywords": {},   # {"قیمت": "پاسخ ..."}
    "content": False,
    "content_keywords": {},     # {"کلیدواژه": "جایگزین"}
    "clock_name": False,
    "clock_bio": False,
    "font": None,               # None یا یکی از کلیدهای FONTS
    "name_font": None,
    "bio_font": None,
    "orig_first_name": None,
    "orig_about": None,
    "premium_emoji": False,
    "premium_emoji_map": {},    # {"😀": "5368324170671202286"}
    "antidelete": True,
    "always_online": False,
    "auto_read": False,
    "lock_pv": False,           # فقط مخاطب‌ها بتونن پیوی بدن (بقیه نادیده گرفته میشن)
}

STATE = {}
afk_replied = set()
cache_msgs = {}          # msg_id -> (نام، متن) برای ضدحذف
awaiting = {}            # owner_id -> کلید تنظیمی که منتظر ورودی متنیشیم
muted_chats = set()


def load_state():
    global STATE
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as f:
            saved = json.load(f)
        STATE = {**DEFAULT_STATE, **saved}
    else:
        STATE = dict(DEFAULT_STATE)


def save_state():
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(STATE, f, ensure_ascii=False, indent=2)


# فونت‌های یونیکد برای «فونت پیام»
FONTS = {
    "sans_bold": "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇0123456789",
    "script": "𝒜𝐵𝒞𝒟𝐸𝐹𝒢𝐻𝐼𝒥𝒦𝐿𝑀𝒩𝒪𝒫𝒬𝑅𝒮𝒯𝒰𝒱𝒲𝒳𝒴𝒵𝒶𝒷𝒸𝒹ℯ𝒻𝑔𝒽𝒾𝒿𝓀𝓁𝓂𝓃ℴ𝓅𝓆𝓇𝓈𝓉𝓊𝓋𝓌𝓍𝓎𝓏0123456789",
    "double": "𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆℗𝕼ℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝕒𝕓𝕔𝕕𝕖𝕗𝕘𝕙𝕚𝕛𝕜𝕝𝕞𝕟𝕠𝕡𝕢𝕣𝕤𝕥𝕦𝕧𝕨𝕩𝕪𝕫0123456789",
    "mono": "𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣0123456789",
    "circled": "ⒶⒷⒸⒹⒺⒻⒼⒽⒾⒿⓀⓁⓂⓃⓄⓅⓆⓇⓈⓉⓊⓋⓌⓍⓎⓏⓐⓑⓒⓓⓔⓕⓖⓗⓘⓙⓚⓛⓜⓝⓞⓟⓠⓡⓢⓣⓤⓥⓦⓧⓨⓩ0123456789",
    "fullwidth": "ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ０１２３４５６７８９",
    "italic_sans": "𝘈𝘉𝘊𝘋𝘌𝘍𝘎𝘏𝘐𝘑𝘒𝘓𝘔𝘕𝘖𝘗𝘘𝘙𝘚𝘛𝘜𝘝𝘞𝘟𝘠𝘡𝘢𝘣𝘤𝘥𝘦𝘧𝘨𝘩𝘪𝘫𝘬𝘭𝘮𝘯𝘰𝘱𝘲𝘳𝘴𝘵𝘶𝘷𝘸𝘹𝘺𝘻0123456789",
}
_LATIN = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
FONT_LABELS = {
    "normal": "🚫 عادی", "sans_bold": "𝗕 بولد", "script": "𝒮 شکسته", "double": "𝔻 دوخط",
    "mono": "𝙼 مونو", "circled": "Ⓒ دایره‌ای", "fullwidth": "Ｗ عریض", "italic_sans": "𝘐 ایتالیک ضخیم",
}


def apply_font(text, key):
    if not key or key not in FONTS:
        return text
    table = str.maketrans(_LATIN, FONTS[key])
    return text.translate(table)


# ========================= ابزار Bot API =========================
async def api(method, **params):
    try:
        r = await http.post(f"{BASE}/{method}", json=params)
        data = r.json()
        if not data.get("ok"):
            print(f"[bot api] {method} -> {data}")
        return data
    except Exception as ex:
        print("api error:", ex)
        return {}


def B(text, data, style=None):
    b = {"text": text, "callback_data": data}
    if style:
        b["style"] = style
    return b


def onoff(key, label):
    on = STATE.get(key, False)
    return B(f"{'🟢' if on else '🔴'} {label}", f"g:{key}", "success" if on else "danger")


# ========================= صفحات پنل =========================
def page_main():
    return (
        "😎 <b>پنل سلف KING</b>\n"
        "🐸 ارزان‌ترین و پرقدرت‌ترین سلف با امکانات مختلف\n\n"
        "یکی از بخش‌ها رو انتخاب کن 👇",
        [
            [B("🧩 مدیریت سلف", "m:selfmanage", "primary")],
            [B("⬇️ دانلود", "m:download", "primary"), B("🤖 منشی خودکار", "m:secretary", "primary")],
            [B("⬅️ محتوا", "m:content", "primary"), B("🕓 ساعت اسم و بیو", "m:clock", "primary")],
            [B("📰 فونت پیام", "m:font", "primary"), B("💫 ایموجی پریمیوم", "m:pemoji", "primary")],
            [B("🗑 ضد حذف", "m:antidel", "primary"), B("🛠 ابزار مدیریت", "m:modtools", "primary")],
            [B("🎵 آهنگ‌یاب", "m:songid", "primary"), B("🖼 ساخت استیکر", "m:sticker", "primary")],
            [B("📝 ابزارها", "m:tools", "primary"), B("🪙 نرخ ارز", "m:currency", "primary")],
            [B("⚙ تنظیمات حساب", "m:account", "primary")],
            [B("❌ بستن", "x:close", "danger")],
        ],
    )


def page_selfmanage():
    on = STATE["enabled"]
    return (
        f"🧩 <b>مدیریت سلف</b>\nوضعیت فعلی: {'🟢 روشن' if on else '🔴 خاموش'}",
        [
            [B("✅ روشن کردن", "sm:on", "success"), B("⛔ خاموش کردن", "sm:off", "danger")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


def page_download():
    return (
        "⬇️ <b>دانلود</b>\nوقتی روشنه، کافیه لینک یوتیوب، اینستا یا تیک‌تاک رو برام "
        "تو پیوی بفرستی، خودم فایلش رو دانلود و برات می‌فرستم.",
        [[onoff("download", "دانلود خودکار")], [B("🔙 بازگشت", "m:main")]],
    )


def page_secretary():
    kw = STATE["secretary_keywords"]
    return (
        "🤖 <b>منشی خودکار</b>\nوقتی روشنه، به پیوی‌هات خودکار جواب می‌ده.\n"
        f"پاسخ پیش‌فرض: <i>{STATE['secretary_default']}</i>\n"
        f"کلیدواژه‌های اختصاصی: {len(kw)} مورد",
        [
            [onoff("secretary", "منشی خودکار")],
            [B("✏️ تغییر پاسخ پیش‌فرض", "cfg:secretary_default", "primary")],
            [B("➕ افزودن کلیدواژه", "cfg:secretary_kw", "primary"),
             B("🗑 پاک‌کردن کلیدواژه‌ها", "a:secretary_kw_clear", "danger")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


def page_content():
    kw = STATE["content_keywords"]
    return (
        "⬅️ <b>محتوا</b>\nبا تعریف یه کلیدواژه، هر جا تو پیام خروجیت اون کلمه رو "
        f"بنویسی خودکار با متن جایگزین عوض می‌شه.\nموارد تعریف‌شده: {len(kw)}",
        [
            [onoff("content", "جایگزینی خودکار")],
            [B("➕ افزودن کلیدواژه", "cfg:content_kw", "primary"),
             B("🗑 پاک‌کردن همه", "a:content_kw_clear", "danger")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


def page_clock():
    return (
        "🕓 <b>ساعت اسم و بیو</b>\nساعت رو کنار اسمت یا تو بیوت می‌ذاره و هر دقیقه آپدیت می‌کنه.",
        [
            [onoff("clock_name", "ساعت کنار اسم")],
            [onoff("clock_bio", "ساعت توی بیو")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


def page_font():
    cur = STATE["font"]
    rows, row = [], []
    for key, label in FONT_LABELS.items():
        active = (cur is None and key == "normal") or cur == key
        row.append(B(label, f"f:{key}", "success" if active else "primary"))
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append([B("📝 فونت اسم و بیو", "m:fontprofile", "primary")])
    rows.append([B("🔙 بازگشت", "m:main")])
    return "📰 <b>فونت پیام</b>\nفونت همه پیام‌های خروجیت رو انتخاب کن.", rows


def page_fontprofile():
    name_cur = STATE["name_font"]
    bio_cur = STATE["bio_font"]
    rows = [[B("— اسم —", "noop")]]
    row = []
    for key, label in FONT_LABELS.items():
        active = (name_cur is None and key == "normal") or name_cur == key
        row.append(B(label, f"nf:{key}", "success" if active else "primary"))
        if len(row) == 2:
            rows.append(row); row = []
    if row:
        rows.append(row); row = []

    rows.append([B("— بیو —", "noop")])
    for key, label in FONT_LABELS.items():
        active = (bio_cur is None and key == "normal") or bio_cur == key
        row.append(B(label, f"bf:{key}", "success" if active else "primary"))
        if len(row) == 2:
            rows.append(row); row = []
    if row:
        rows.append(row)

    rows.append([B("🔙 بازگشت", "m:font")])
    note = ""
    if STATE["clock_bio"]:
        note = "\n⚠️ چون «ساعت توی بیو» روشنه، فونت بیو نادیده گرفته می‌شه."
    return (f"📝 <b>فونت اسم و بیو</b>\nاسم و بیوی پروفایلت فوری عوض می‌شه.{note}", rows)


def page_pemoji():
    mp = STATE["premium_emoji_map"]
    return (
        "💫 <b>ایموجی پریمیوم</b>\nهر ایموجی ساده که تنظیم کنی، تو پیام‌های خروجیت با "
        "ایموجی پریمیوم موردنظرت جایگزین می‌شه (پیام از طرف ربات کمکی فرستاده می‌شه، پس "
        "نیازی به Premium خودت نیست).\n"
        "📣 تو کانال هم کار می‌کنه، به شرطی که ربات کمکی رو به کانال اضافه کرده باشی و "
        "اجازه ارسال پیام بهش داده باشی.\n"
        "برای تنظیم، تو هر چتی بنویس:\n"
        "<code>.تنظیم ایموجی پریمیوم 😀</code> + یه ایموجی پریمیوم واقعی\n"
        f"تنظیم‌شده: {len(mp)} مورد",
        [
            [onoff("premium_emoji", "فعال‌سازی")],
            [B("➕ افزودن نگاشت", "cfg:pemoji_add", "primary"),
             B("🗑 پاک‌کردن همه", "a:pemoji_clear", "danger")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


def page_antidel():
    return (
        "🗑 <b>ضد حذف</b>\nپیام‌های پاک‌شده یا ویرایش‌شده‌ی پیوی‌هات رو توی «پیام‌های ذخیره‌شده» "
        "برات می‌فرسته.",
        [[onoff("antidelete", "ضد حذف")], [B("🔙 بازگشت", "m:main")]],
    )


def page_modtools():
    return (
        "🛠 <b>ابزار مدیریت گروه</b>\nتوی گروه، روی پیام شخص موردنظر ریپلای کن و یکی از "
        "دستورهای متنی زیر رو بزن (این‌ها نیاز به ریپلای دارن، به همین خاطر دکمه‌ای نمی‌شن):\n\n"
        "🔇 <code>.سکوت</code> — ساکت کردن عضو\n"
        "👢 <code>.اخراج</code> — حذف عضو از گروه\n"
        "🧹 <code>.پاکسازی 20</code> — حذف ۲۰ پیام آخر گروه",
        [[B("🔙 بازگشت", "m:main")]],
    )


def page_songid():
    status = "تنظیم‌شده ✅" if AUDD_API_KEY else "تنظیم‌نشده ❌ (کلید AUDD_API_KEY رو ست کن)"
    return (
        f"🎵 <b>آهنگ‌یاب</b>\nوضعیت کلید سرویس: {status}\n\n"
        "یه ویس یا فایل صوتی رو تو پیوی ریپلای کن و بنویس <code>.آهنگ</code> تا اسمش رو پیدا کنم.",
        [[B("🔙 بازگشت", "m:main")]],
    )


def page_sticker():
    return (
        "🖼 <b>ساخت استیکر</b>\nروی یه پیام متنی ریپلای کن و بنویس <code>.استیکر</code> "
        "تا برات حباب چت با اسم و متنش بسازم.",
        [[B("🔙 بازگشت", "m:main")]],
    )


def page_tools():
    return (
        "📝 <b>ابزارها</b>\nهر کدوم رو با ریپلای یا دستور متنی کوتاه زیر استفاده کن:\n\n"
        "🎙 <code>.ویس</code> (ریپلای روی متن) — تبدیل متن به ویس\n"
        "🌐 <code>.ترجمه en</code> (ریپلای) — ترجمه به زبان مشخص‌شده\n"
        "🧮 <code>.حساب 2+2*5</code> — ماشین‌حساب\n"
        "🔗 <code>.qr متن یا لینک</code> — ساخت QR کد",
        [[B("🔙 بازگشت", "m:main")]],
    )


def page_currency():
    return ("🪙 <b>نرخ ارز</b>\nدر حال دریافت نرخ لحظه‌ای ارزها...", [[B("🔙 بازگشت", "m:main")]])


def page_account():
    return (
        "⚙ <b>تنظیمات حساب</b>",
        [
            [onoff("always_online", "آنلاین همیشگی")],
            [onoff("auto_read", "خواندن خودکار پیام‌ها")],
            [onoff("lock_pv", "قفل پی‌وی (فقط مخاطب‌ها)")],
            [B("🔙 بازگشت", "m:main")],
        ],
    )


PAGES = {
    "main": page_main, "selfmanage": page_selfmanage, "download": page_download,
    "secretary": page_secretary, "content": page_content, "clock": page_clock,
    "font": page_font, "fontprofile": page_fontprofile, "pemoji": page_pemoji,
    "antidel": page_antidel, "modtools": page_modtools, "songid": page_songid,
    "sticker": page_sticker, "tools": page_tools, "currency": page_currency,
    "account": page_account,
}


async def apply_name_font(key):
    STATE["name_font"] = None if key == "normal" else key
    save_state()
    base = STATE.get("orig_first_name") or ""
    new_name = apply_font(base, STATE["name_font"]) if STATE["name_font"] else base
    try:
        await client(UpdateProfileRequest(first_name=new_name or "User"))
    except Exception as ex:
        print("name font error:", ex)


async def apply_bio_font(key):
    STATE["bio_font"] = None if key == "normal" else key
    save_state()
    if STATE["clock_bio"]:
        return  # ساعت اولویت داره؛ بیو هر دقیقه با ساعت بازنویسی می‌شه
    base = STATE.get("orig_about") or ""
    new_about = apply_font(base, STATE["bio_font"]) if STATE["bio_font"] else base
    try:
        await client(UpdateProfileRequest(about=new_about))
    except Exception as ex:
        print("bio font error:", ex)


async def render_page(name):
    if name == "currency":
        try:
            r = await http.get("https://api.exchangerate.host/latest", params={"base": "USD",
                                "symbols": "EUR,GBP,TRY,AED"})
            d = r.json()["rates"]
            text = ("🪙 <b>نرخ ارز</b> (بر مبنای ۱ دلار)\n\n"
                    f"🇪🇺 یورو: {d['EUR']:.3f}\n🇬🇧 پوند: {d['GBP']:.3f}\n"
                    f"🇹🇷 لیر: {d['TRY']:.2f}\n🇦🇪 درهم: {d['AED']:.2f}")
            return text, [[B("🔄 بروزرسانی", "m:currency", "primary")], [B("🔙 بازگشت", "m:main")]]
        except Exception:
            return "🪙 دریافت نرخ ارز ناموفق بود، دوباره امتحان کن.", [[B("🔙 بازگشت", "m:main")]]
    return PAGES[name]()


# ========================= دکمه‌ها (ربات کمکی) =========================
async def send_panel_via_bot(chat_id, page="main"):
    """با اینلاین‌کوئری ربات کمکی، پیام دکمه‌دار تو همون چت ارسال می‌شه.
    محتوای واقعی صفحه بعداً، وقتی آپدیت chosen_inline_result از تلگرام رسید
    (با inline_message_id واقعی)، جایگزین پیام موقت می‌شه."""
    results = await client.inline_query(BOT_USERNAME, "panel")
    await results[0].click(chat_id, hide_via=True)


async def on_inline_query(q):
    if q["from"]["id"] != OWNER_ID:
        return await api("answerInlineQuery", inline_query_id=q["id"], results=[], cache_time=0)
    result = {
        "type": "article", "id": "panel", "title": "😎 پنل KING",
        "input_message_content": {"message_text": "در حال بارگذاری...", "parse_mode": "HTML"},
        "reply_markup": {"inline_keyboard": [[B("⏳", "noop")]]},
    }
    await api("answerInlineQuery", inline_query_id=q["id"], results=[result],
              cache_time=0, is_personal=True)


async def on_chosen_inline_result(cir):
    """وقتی کاربر نتیجه‌ی اینلاین کوئری رو کلیک می‌کنه، این آپدیت با inline_message_id
    واقعی می‌رسه؛ تازه اینجاست که می‌تونیم محتوای واقعی صفحه رو داخلش بذاریم."""
    if cir["from"]["id"] != OWNER_ID:
        return
    inline_id = cir.get("inline_message_id")
    if inline_id:
        await edit_panel(inline_id, "main")


async def edit_panel(inline_id, page):
    text, kb = await render_page(page)
    await api("editMessageText", inline_message_id=inline_id, text=text,
              parse_mode="HTML", reply_markup={"inline_keyboard": kb})


async def ask_input(inline_id, key, prompt):
    awaiting[OWNER_ID] = (key, inline_id)
    await api("editMessageText", inline_message_id=inline_id,
              text=f"✏️ {prompt}\n\nپاسخت رو همین‌جا (در پیوی خودت/پیام‌های ذخیره‌شده) بفرست.",
              parse_mode="HTML", reply_markup={"inline_keyboard": [[B("🔙 انصراف", "m:main")]]})


async def on_callback(cq):
    if cq["from"]["id"] != OWNER_ID:
        return await api("answerCallbackQuery", callback_query_id=cq["id"],
                         text="این پنل مال تو نیست 😉", show_alert=True)
    inline_id = cq.get("inline_message_id")
    data = cq["data"]
    qid = cq["id"]
    if not inline_id or data == "noop":
        return await api("answerCallbackQuery", callback_query_id=qid)

    kind, _, val = data.partition(":")
    alert = None
    page = "main"

    if kind == "m":
        page = val
    elif kind == "x":
        await api("answerCallbackQuery", callback_query_id=qid)
        return await api("editMessageText", inline_message_id=inline_id,
                         text="🔒 پنل بسته شد. برای باز کردنِ دوباره بنویس: <b>.پنل</b>",
                         parse_mode="HTML", reply_markup={"inline_keyboard": []})
    elif kind == "sm":
        STATE["enabled"] = (val == "on")
        save_state()
        alert = "✅ سلف روشن شد" if STATE["enabled"] else "⛔ سلف خاموش شد"
        page = "selfmanage"
    elif kind == "g":
        STATE[val] = not STATE.get(val, False)
        save_state()
        if val == "clock_name" and not STATE["clock_name"]:
            try:
                await client(UpdateProfileRequest(last_name=""))
            except Exception:
                pass
        page = {
            "download": "download", "secretary": "secretary", "content": "content",
            "clock_name": "clock", "clock_bio": "clock", "premium_emoji": "pemoji",
            "antidelete": "antidel", "always_online": "account", "auto_read": "account",
            "lock_pv": "account",
        }.get(val, "main")
    elif kind == "f":
        STATE["font"] = None if val == "normal" else val
        save_state()
        page = "font"
    elif kind == "nf":
        await apply_name_font(val)
        page = "fontprofile"
    elif kind == "bf":
        await apply_bio_font(val)
        page = "fontprofile"
    elif kind == "a":
        if val == "secretary_kw_clear":
            STATE["secretary_keywords"].clear(); save_state(); alert = "پاک شد ✅"; page = "secretary"
        elif val == "content_kw_clear":
            STATE["content_keywords"].clear(); save_state(); alert = "پاک شد ✅"; page = "content"
        elif val == "pemoji_clear":
            STATE["premium_emoji_map"].clear(); save_state(); alert = "پاک شد ✅"; page = "pemoji"
    elif kind == "cfg":
        prompts = {
            "secretary_default": "پاسخ پیش‌فرض منشی رو بفرست.",
            "secretary_kw": "به این شکل بفرست: <code>کلیدواژه | پاسخ</code>",
            "content_kw": "به این شکل بفرست: <code>کلیدواژه | جایگزین</code>",
            "pemoji_add": "به این شکل بفرست: <code>😀 | 5368324170671202286</code>\n"
                          "(عدد سمت راست، آیدی عددی ایموجی پریمیومته)",
        }
        await api("answerCallbackQuery", callback_query_id=qid)
        return await ask_input(inline_id, val, prompts[val])

    await api("answerCallbackQuery", callback_query_id=qid, text=alert, show_alert=bool(alert))
    await edit_panel(inline_id, page)


async def on_bot_message(msg):
    """وقتی مستقیم تو پیوی ربات کمکی پیام بدی: اگه ایموجی پریمیوم توش باشه،
    آیدی عددیش رو برمی‌گردونه تا بتونی تو بخش «ایموجی پریمیوم» پنل ازش استفاده کنی."""
    if msg.get("from", {}).get("id") != OWNER_ID:
        return
    entities = msg.get("entities", []) or []
    custom = [en for en in entities if en.get("type") == "custom_emoji"]
    if not custom:
        return await api("sendMessage", chat_id=msg["chat"]["id"],
                         text="یه ایموجی پریمیوم (از لیست ایموجی‌های Premium خودت) برام بفرست "
                              "تا آیدی عددیش رو بهت بدم.")
    text = msg.get("text", "")
    lines = ["💫 آیدی‌های پیدا‌شده:"]
    for en in custom:
        piece = text[en["offset"]: en["offset"] + en["length"]]
        lines.append(f"{piece} → <code>{en['custom_emoji_id']}</code>")
    await api("sendMessage", chat_id=msg["chat"]["id"], text="\n".join(lines), parse_mode="HTML")


async def bot_poll_loop():
    offset = None
    while True:
        r = await api("getUpdates", timeout=30, offset=offset,
                      allowed_updates=["message", "inline_query", "chosen_inline_result", "callback_query"])
        for u in r.get("result", []):
            offset = u["update_id"] + 1
            try:
                if "message" in u:
                    await on_bot_message(u["message"])
                elif "inline_query" in u:
                    await on_inline_query(u["inline_query"])
                elif "chosen_inline_result" in u:
                    await on_chosen_inline_result(u["chosen_inline_result"])
                elif "callback_query" in u:
                    await on_callback(u["callback_query"])
            except Exception as ex:
                print("update error:", ex)
        if not r.get("result"):
            await asyncio.sleep(2)


# ========================= دستورهای متنی کوتاه (همه‌جا کار می‌کنن) =========================
def cmd(name):
    return events.NewMessage(outgoing=True, pattern=rf"^\.{name}(?:\s+([\s\S]*))?$")


@client.on(cmd("پنل"))
async def open_panel(e):
    await e.delete()
    await send_panel_via_bot(e.chat_id)


@client.on(cmd("ساعت"))
async def quick_clock(e):
    await e.delete()
    STATE["clock_name"] = not STATE["clock_name"]
    save_state()
    msg = await client.send_message(e.chat_id, f"🕓 ساعت کنار اسم: {'🟢 روشن شد' if STATE['clock_name'] else '🔴 خاموش شد'}")
    await asyncio.sleep(3)
    await msg.delete()


@client.on(cmd("حذف"))
async def quick_del(e):
    arg = (e.pattern_match.group(1) or "").strip()
    # .حذف ایموجی پریمیوم 😀  ← حذف یه نگاشت ایموجی پریمیوم
    if arg.startswith("ایموجی پریمیوم"):
        await e.delete()
        emoji_key = arg[len("ایموجی پریمیوم"):].strip()
        if emoji_key in STATE["premium_emoji_map"]:
            del STATE["premium_emoji_map"][emoji_key]
            save_state()
            msg = await client.send_message(e.chat_id, f"🗑 نگاشت {emoji_key} حذف شد.")
        else:
            msg = await client.send_message(e.chat_id, "⚠️ همچین نگاشتی پیدا نشد.")
        await asyncio.sleep(4)
        return await msg.delete()

    # حالت عادی: حذف N پیام آخر خودت
    try:
        n = int(arg or 1)
    except ValueError:
        n = 1
    ids = [e.id]
    async for m in client.iter_messages(e.chat_id, from_user="me", limit=n + 1):
        if m.id != e.id:
            ids.append(m.id)
    await client.delete_messages(e.chat_id, ids)


@client.on(cmd("تنظیم ایموجی پریمیوم"))
async def set_pemoji_cmd(e):
    await e.delete()
    arg = (e.pattern_match.group(1) or "").strip()
    tokens = arg.split()
    custom = [en for en in (e.message.entities or []) if isinstance(en, MessageEntityCustomEmoji)]

    if len(tokens) < 2 or not custom:
        msg = await client.send_message(
            e.chat_id,
            "⚠️ فرمت درست:\n"
            "<code>.تنظیم ایموجی پریمیوم 😀</code> و بعدش یه ایموجی پریمیوم واقعی رو از "
            "کیبورد ایموجی خودت (بخش Premium) انتخاب کن و همون‌جا بچسبون.\n"
            "باید حتماً خودِ ایموجی پریمیوم رو بفرستی، نه آیدیش رو.",
            parse_mode="html",
        )
        await asyncio.sleep(6)
        return await msg.delete()

    simple_emoji = tokens[0]
    doc_id = str(custom[0].document_id)
    STATE["premium_emoji_map"][simple_emoji] = doc_id
    save_state()
    msg = await client.send_message(e.chat_id, f"✅ ثبت شد: {simple_emoji} → <code>{doc_id}</code>",
                                     parse_mode="html")
    await asyncio.sleep(4)
    await msg.delete()


@client.on(cmd("لیست ایموجی پریمیوم"))
async def list_pemoji_cmd(e):
    mp = STATE["premium_emoji_map"]
    if not mp:
        return await e.edit("هنوز هیچ نگاشت ایموجی پریمیومی ثبت نشده.")
    lines = ["💫 <b>نگاشت‌های فعلی:</b>"] + [f"{k} → <code>{v}</code>" for k, v in mp.items()]
    await e.edit("\n".join(lines), parse_mode="html")


@client.on(cmd("سکوت"))
async def mute_member(e):
    await e.delete()
    if not e.is_reply or not e.is_group:
        return
    r = await e.get_reply_message()
    try:
        await client(EditBannedRequest(e.chat_id, r.sender_id,
                     ChatBannedRights(until_date=None, send_messages=True)))
        msg = await client.send_message(e.chat_id, "🔇 کاربر ساکت شد.")
    except Exception as ex:
        msg = await client.send_message(e.chat_id, f"⚠️ خطا: {ex}")
    await asyncio.sleep(4)
    await msg.delete()


@client.on(cmd("اخراج"))
async def kick_member(e):
    await e.delete()
    if not e.is_reply or not e.is_group:
        return
    r = await e.get_reply_message()
    try:
        await client.kick_participant(e.chat_id, r.sender_id)
        msg = await client.send_message(e.chat_id, "👢 کاربر اخراج شد.")
    except Exception as ex:
        msg = await client.send_message(e.chat_id, f"⚠️ خطا: {ex}")
    await asyncio.sleep(4)
    await msg.delete()


@client.on(cmd("پاکسازی"))
async def purge(e):
    try:
        n = int(e.pattern_match.group(1) or 10)
    except ValueError:
        n = 10
    ids = [e.id]
    async for m in client.iter_messages(e.chat_id, limit=n):
        ids.append(m.id)
    await client.delete_messages(e.chat_id, ids)


@client.on(cmd("ویس"))
async def tts(e):
    await e.delete()
    if not e.is_reply:
        return
    r = await e.get_reply_message()
    if not r.raw_text:
        return
    try:
        from gtts import gTTS
        path = "/tmp/tts.mp3"
        gTTS(r.raw_text, lang="fa").save(path)
        await client.send_file(e.chat_id, path, voice_note=True)
        os.remove(path)
    except Exception as ex:
        m = await client.send_message(e.chat_id, f"⚠️ خطا در ساخت ویس: {ex}")
        await asyncio.sleep(4); await m.delete()


@client.on(cmd("ترجمه"))
async def translate(e):
    await e.delete()
    if not e.is_reply:
        return
    target = (e.pattern_match.group(1) or "en").strip()
    r = await e.get_reply_message()
    try:
        from deep_translator import GoogleTranslator
        out = GoogleTranslator(source="auto", target=target).translate(r.raw_text)
        await client.send_message(e.chat_id, f"🌐 {out}")
    except Exception as ex:
        m = await client.send_message(e.chat_id, f"⚠️ خطا در ترجمه: {ex}")
        await asyncio.sleep(4); await m.delete()


@client.on(cmd("حساب"))
async def calc(e):
    expr = (e.pattern_match.group(1) or "").strip()
    if not re.fullmatch(r"[0-9+\-*/().\s%]+", expr):
        return await e.edit("🧮 فقط عدد و + - * / ( ) مجازه.")
    try:
        result = eval(expr, {"__builtins__": {}})
        await e.edit(f"🧮 `{expr}` = **{result}**")
    except Exception:
        await e.edit("⚠️ عبارت نامعتبره.")


@client.on(cmd("qr"))
async def make_qr(e):
    await e.delete()
    text = (e.pattern_match.group(1) or "").strip()
    if not text:
        return
    try:
        import qrcode
        img = qrcode.make(text)
        path = "/tmp/qr.png"
        img.save(path)
        await client.send_file(e.chat_id, path)
        os.remove(path)
    except Exception as ex:
        m = await client.send_message(e.chat_id, f"⚠️ خطا در ساخت QR: {ex}")
        await asyncio.sleep(4); await m.delete()


@client.on(cmd("آهنگ"))
async def song_id(e):
    await e.delete()
    if not e.is_reply or not AUDD_API_KEY:
        return
    r = await e.get_reply_message()
    if not r.media:
        return
    path = await r.download_media("/tmp/song_input")
    try:
        with open(path, "rb") as f:
            resp = await http.post("https://api.audd.io/", data={"api_token": AUDD_API_KEY, "return": "spotify"},
                                    files={"file": f})
        data = resp.json().get("result")
        if data:
            await client.send_message(e.chat_id, f"🎵 {data['artist']} — {data['title']}")
        else:
            m = await client.send_message(e.chat_id, "❌ آهنگ شناسایی نشد.")
            await asyncio.sleep(4); await m.delete()
    finally:
        if os.path.exists(path):
            os.remove(path)


@client.on(cmd("استیکر"))
async def make_sticker(e):
    await e.delete()
    if not e.is_reply:
        return
    r = await e.get_reply_message()
    if not r.raw_text:
        return
    try:
        from PIL import Image, ImageDraw, ImageFont
        W, H = 512, 300
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([20, 20, W - 20, H - 60], radius=30, fill=(0, 122, 255, 255))
        d.polygon([(60, H - 60), (100, H - 60), (60, H - 20)], fill=(0, 122, 255, 255))
        try:
            font = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
        except Exception:
            font = ImageFont.load_default()
        text = r.raw_text[:120]
        d.multiline_text((45, 45), text, fill="white", font=font)
        path = "/tmp/bubble.webp"
        img.save(path, "WEBP")
        await client.send_file(e.chat_id, path, force_document=False, attributes=[])
        os.remove(path)
    except Exception as ex:
        m = await client.send_message(e.chat_id, f"⚠️ خطا در ساخت استیکر: {ex}")
        await asyncio.sleep(4); await m.delete()


URL_RE = re.compile(r"https?://\S+")


@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def incoming_pv(e):
    if not STATE["enabled"]:
        return
    sender = await e.get_sender()
    if getattr(sender, "bot", False):
        return

    if STATE["lock_pv"]:
        contacts = await client.get_contacts()
        if e.sender_id not in [c.id for c in contacts]:
            return await e.delete()

    if STATE["antidelete"]:
        name = getattr(sender, "first_name", None) or str(e.sender_id)
        cache_msgs[e.id] = (name, e.raw_text or "[مدیا]")
        if len(cache_msgs) > 5000:
            cache_msgs.pop(next(iter(cache_msgs)))

    if STATE["download"] and e.raw_text and URL_RE.search(e.raw_text):
        url = URL_RE.search(e.raw_text).group(0)
        if any(d in url for d in ("youtube.com", "youtu.be", "instagram.com", "tiktok.com")):
            await handle_download(e, url)
            return

    if STATE["secretary"] and e.sender_id not in afk_replied:
        reply = STATE["secretary_default"]
        for kw, ans in STATE["secretary_keywords"].items():
            if kw in (e.raw_text or ""):
                reply = ans
                break
        afk_replied.add(e.sender_id)
        await e.reply(reply)


async def send_with_premium_emoji(chat_id, text):
    """متن رو با تگ HTML مخصوص ایموجی پریمیوم می‌سازه و از طریق ربات کمکی می‌فرسته.
    فقط تو چت‌هایی جواب می‌ده که ربات از قبل توشون حضور داره (پیام‌های ذخیره‌شده
    با خودت، یا گروهی که ربات بهش اضافه شده)."""
    import html
    mapping = STATE["premium_emoji_map"]
    out = []
    for ch in text:
        if ch in mapping:
            out.append(f'<tg-emoji emoji-id="{mapping[ch]}">{html.escape(ch)}</tg-emoji>')
        else:
            out.append(html.escape(ch))
    r = await api("sendMessage", chat_id=chat_id, text="".join(out), parse_mode="HTML")
    return bool(r.get("ok"))


async def handle_download(e, url):
    status = await e.reply("⏳ در حال دانلود...")
    try:
        import yt_dlp
        path = f"/tmp/dl_{int(time.time())}.%(ext)s"
        opts = {"outtmpl": path, "format": "best", "quiet": True}
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=True)
            fname = ydl.prepare_filename(info)
        await client.send_file(e.chat_id, fname, caption=info.get("title", ""))
        os.remove(fname)
    except Exception as ex:
        await status.edit(f"⚠️ دانلود ناموفق بود: {ex}")
        return
    await status.delete()


# پیام‌هایی که منتظرشون هستیم (تنظیم کلیدواژه و غیره) — فقط در پیوی خود کاربر؛
# اما فونت/محتوا/ایموجی‌پریمیوم روی هر پیام خروجی (پیوی یا گروه) اعمال می‌شه.
@client.on(events.NewMessage(outgoing=True))
async def capture_config(e):
    key_info = awaiting.get(OWNER_ID) if e.is_private else None
    if key_info and e.raw_text and not e.raw_text.startswith("."):
        key, inline_id = key_info
        val = e.raw_text.strip()
        try:
            if key == "secretary_default":
                STATE["secretary_default"] = val
            elif key == "secretary_kw":
                k, _, v = val.partition("|")
                STATE["secretary_keywords"][k.strip()] = v.strip()
            elif key == "content_kw":
                k, _, v = val.partition("|")
                STATE["content_keywords"][k.strip()] = v.strip()
            elif key == "pemoji_add":
                k, _, v = val.partition("|")
                STATE["premium_emoji_map"][k.strip()] = v.strip()
            save_state()
            await e.delete()
            del awaiting[OWNER_ID]
            await edit_panel(inline_id, "main")
        except Exception as ex:
            print("config capture error:", ex)
        return

    # ایموجی پریمیوم روی استیکر: اگه ایموجیِ خودِ استیکر تو نگاشت‌ها باشه،
    # استیکر حذف و همون ایموجی پریمیوم به‌جاش فرستاده می‌شه.
    if STATE["premium_emoji"] and e.sticker and not e.via_bot_id:
        alt = next((a.alt for a in (e.sticker.attributes or [])
                    if isinstance(a, DocumentAttributeSticker) and a.alt), None)
        if alt and alt in STATE["premium_emoji_map"]:
            ok = await send_with_premium_emoji(e.chat_id, alt)
            if ok:
                return await e.delete()
        return  # استیکری که نگاشت نداره، دست‌نخورده می‌مونه

    # اعمال فونت / جایگزینی محتوا / ایموجی پریمیوم روی پیام‌های عادی خروجی
    if e.via_bot_id or e.message.entities or not e.raw_text or e.raw_text.startswith("."):
        return
    new_text = e.raw_text
    changed = False
    if STATE["content"]:
        for k, v in STATE["content_keywords"].items():
            if k in new_text:
                new_text = new_text.replace(k, v)
                changed = True
    if STATE["font"]:
        new_text = apply_font(new_text, STATE["font"])
        changed = True

    has_premium = STATE["premium_emoji"] and any(ch in STATE["premium_emoji_map"] for ch in new_text)
    if has_premium:
        ok = await send_with_premium_emoji(e.chat_id, new_text)
        if ok:
            return await e.delete()
        # اگه ربات نتونست تو این چت پیام بده (مثلاً پیوی با یه نفر که ربات رو استارت نکرده)
        # حداقل فونت/جایگزینی محتوا رو روی همون پیام خودت اعمال کن.

    if changed:
        await e.edit(new_text)


@client.on(events.MessageEdited(incoming=True, func=lambda e: e.is_private))
async def on_edited(e):
    if not STATE["antidelete"]:
        return
    sender = await e.get_sender()
    name = getattr(sender, "first_name", None) or str(e.sender_id)
    await client.send_message("me", f"✏️ پیام ویرایش‌شده از <b>{name}</b>:\n{e.raw_text}", parse_mode="html")


@client.on(events.MessageDeleted())
async def on_deleted(e):
    if not STATE["antidelete"]:
        return
    for mid in e.deleted_ids:
        if mid in cache_msgs:
            name, text = cache_msgs.pop(mid)
            await client.send_message("me", f"🗑 پیام حذف‌شده از <b>{name}</b>:\n{text}", parse_mode="html")


# ========================= لوپ‌های پس‌زمینه =========================
async def background_loop():
    last_clock = None
    tick = 0
    while True:
        tick += 1
        if STATE["enabled"]:
            if STATE["clock_name"] or STATE["clock_bio"]:
                now = tehran_now().strftime("%H:%M")
                if now != last_clock:
                    try:
                        if STATE["clock_name"]:
                            await client(UpdateProfileRequest(last_name=now))
                        if STATE["clock_bio"]:
                            await client(UpdateProfileRequest(about=now))
                        last_clock = now
                    except Exception as ex:
                        print("clock error:", ex)
            if STATE["always_online"] and tick % 3 == 0:
                try:
                    await client.send_read_acknowledge("me")
                except Exception:
                    pass
        await asyncio.sleep(20)


# ========================= وب‌سرور سلامت (برای رندر) =========================
# رندر برای تشخیص اینکه سرویس زنده‌ست، نیاز داره یه پورت باز باشه و جواب HTTP بده.
# این وب‌سرور فقط همین کارو می‌کنه؛ هیچ ربطی به منطق سلف نداره.
async def handle_health(request):
    return web.Response(text="✅ سلف KING روشنه و زنده‌ست.")


async def start_webserver():
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", "10000"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"🌐 وب‌سرور سلامت روی پورت {port} بالا اومد.")


# ========================= اجرا =========================
async def main():
    global OWNER_ID, BOT_USERNAME
    load_state()
    await client.start()  # <-- ورود مستقیم: شماره / کد / رمز دومرحله‌ای همین‌جا پرسیده می‌شه
    me = await client.get_me()
    OWNER_ID = me.id
    if STATE.get("orig_first_name") is None:
        STATE["orig_first_name"] = me.first_name or ""
        save_state()
    if STATE.get("orig_about") is None:
        try:
            full = await client(GetFullUserRequest(me.id))
            STATE["orig_about"] = full.full_user.about or ""
            save_state()
        except Exception as ex:
            print("get bio error:", ex)
    info = await api("getMe")
    BOT_USERNAME = info["result"]["username"]
    print(f"✅ سلف با موفقیت ساخته شد.\nربات کمکی: @{BOT_USERNAME}")
    print("برای دریافت پنل، در پیام‌های ذخیره‌شده یا هر چتی بنویس: .پنل")
    await asyncio.gather(
        bot_poll_loop(), background_loop(), start_webserver(), client.run_until_disconnected()
    )


if __name__ == "__main__":
    client.loop.run_until_complete(main())
