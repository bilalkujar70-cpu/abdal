# ---------- BOT ADMIN / USERS ----------
BOT_TOKEN = os.getenv("BOT_TOKEN", "") or globals().get("BOT_TOKEN", "")
USERS_FILE = BASE / "users.json"
try:
    USERS = json.loads(USERS_FILE.read_text(encoding="utf-8")) if USERS_FILE.exists() else {}
except Exception:
    USERS = {}

def move_failed_accounts_to_da(failed_records):
    """Append failed account records to da.json and remove them from acc.json."""
    if not failed_records:
        return 0
    try:
        path = ACC_FILE
        da_path = BASE / "da.json"
        raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(raw, list):
            raw = []

        failed_keys = set()
        records = []
        for rec in failed_records:
            if not isinstance(rec, dict):
                continue
            key = rec.get("uid")
            if key is None:
                key = rec.get("account_id")
            if key is not None:
                failed_keys.add(str(key))
                records.append(rec)

        if not failed_keys:
            return 0

        da_raw = json.loads(da_path.read_text(encoding="utf-8")) if da_path.exists() else []
        if not isinstance(da_raw, list):
            da_raw = []

        existing = set()
        for rec in da_raw:
            if isinstance(rec, dict):
                key = rec.get("uid")
                if key is None:
                    key = rec.get("account_id")
                if key is not None:
                    existing.add(str(key))

        added = 0
        for rec in records:
            key = rec.get("uid")
            if key is None:
                key = rec.get("account_id")
            if str(key) not in existing:
                da_raw.append(rec)
                existing.add(str(key))
                added += 1

        da_tmp = da_path.with_suffix(".json.tmp")
        da_tmp.write_text(json.dumps(da_raw, ensure_ascii=False, indent=2), encoding="utf-8")
        da_tmp.replace(da_path)

        kept = []
        for rec in raw:
            if not isinstance(rec, dict):
                kept.append(rec)
                continue
            key = rec.get("uid")
            if key is None:
                key = rec.get("account_id")
            if key is not None and str(key) in failed_keys:
                continue
            kept.append(rec)

        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
        return added
    except Exception:
        logging.exception("failed to move failed accounts to da.json")
        return 0

def remove_successful_accounts(successful_records):
    """Remove only successfully processed account records from acc.json."""
    if not successful_records:
        return 0
    try:
        path = ACC_FILE
        raw = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        if not isinstance(raw, list):
            return 0

        keys = set()
        for rec in successful_records:
            if isinstance(rec, dict):
                key = rec.get("uid")
                if key is None:
                    key = rec.get("account_id")
                if key is not None:
                    keys.add(str(key))

        if not keys:
            return 0

        kept = []
        removed = 0
        for rec in raw:
            if not isinstance(rec, dict):
                kept.append(rec)
                continue
            key = rec.get("uid")
            if key is None:
                key = rec.get("account_id")
            if key is not None and str(key) in keys:
                removed += 1
            else:
                kept.append(rec)

        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(kept, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(path)
        return removed
    except Exception:
        logging.exception("failed to remove successful accounts")
        return 0

def save_users():
    tmp = USERS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(USERS, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(USERS_FILE)

def register_user(user):
    if not user:
        return False
    uid = str(user.id)
    old = USERS.get(uid, {})
    is_new = not bool(old)
    record = dict(old)
    record.update({
        "id": user.id,
        "name": user.full_name or "",
        "username": user.username or "",
        "blocked": bool(old.get("blocked", False)),
        "messages": int(old.get("messages", 0)) + 1,
        "last_seen": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    })
    USERS[uid] = record
    save_users()
    return is_new

def is_admin(uid):
    return int(uid) == ADMIN_ID

def is_blocked(uid):
    return bool(USERS.get(str(uid), {}).get("blocked", False))

MAINTENANCE_FILE = BASE / "maintenance.json"
def maintenance_enabled():
    try:
        return bool(json.loads(MAINTENANCE_FILE.read_text(encoding="utf-8")).get("enabled", False))
    except Exception:
        return False

def set_maintenance(enabled):
    MAINTENANCE_FILE.write_text(json.dumps({"enabled": bool(enabled)}, ensure_ascii=False, indent=2), encoding="utf-8")

def maintenance_notice():
    return ("🔧 <b>البوت في وضع الصيانة</b>\n\n"
            "نقوم حاليًا بإجراء تحديثات وتحسينات.\n"
            "يرجى المحاولة مرة أخرى بعد انتهاء الصيانة.")

# Custom Telegram emoji IDs can be changed here.
EMOJI_FILE = BASE / "emoji_config.json"
DEFAULT_EMOJIS = {
    "settings": "",
    "skins": "",
    "help": "",
    "support": "",
    "home": "",
    "account": "",
    "language": "",
    "stats": "",
    "users": "",
    "ban": "",
    "unban": "",
    "admins": "",
    "maintenance": "",
    "broadcast": "",
    "cleanup": "",
    "video": "",
    "add": "",
    "remove": "",
    "list": "",
    "info": "",
    "files": "",
    "history": "",
    "report": "",
    "improve": "",
    "back": "",
    "cancel": "",
    "category": "",
    "setting": "",
    "change": "",
    "export": "",
    "clear": "",
    "stars": "5404666019266467874",
    "likes": "5177431733565393227",
    "subs": "5176921066248865589",
    "codes": "5465166573570401247",
    "mystats": "5177431733565393227",
}
try:
    CUSTOM_EMOJIS = {**DEFAULT_EMOJIS, **json.loads(EMOJI_FILE.read_text(encoding="utf-8"))}
except Exception:
    CUSTOM_EMOJIS = dict(DEFAULT_EMOJIS)

def save_emojis():
    EMOJI_FILE.write_text(json.dumps(CUSTOM_EMOJIS, ensure_ascii=False, indent=2), encoding="utf-8")

def strip_normal_emojis(text):
    """Remove ordinary Unicode emoji/symbols from BUTTON labels only.
    Normal emoji in messages/texts are intentionally left untouched.
    """
    if not isinstance(text, str):
        return text
    return re.sub(r"[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002300-\U000023FF\uFE0F\u200D]", "", text).strip()

def emoji_button(text, callback_data, emoji_key=None):
    """Create a button using only Telegram Custom Emoji icons."""
    kwargs = {"text": strip_normal_emojis(text), "callback_data": callback_data}
    if emoji_key and CUSTOM_EMOJIS.get(emoji_key):
        kwargs["icon_custom_emoji_id"] = CUSTOM_EMOJIS[emoji_key]
    try:
        return InlineKeyboardButton(**kwargs)
    except TypeError:
        kwargs.pop("icon_custom_emoji_id", None)
        return InlineKeyboardButton(**kwargs)

def plain_button(text, **kwargs):
    """Plain button helper: never leaves standard emoji in button labels."""
    return InlineKeyboardButton(strip_normal_emojis(text), **kwargs)

EMOJI_NAMES = {
    "settings": "إعدادات الخريطة",
    "skins": "السكنات",
    "account": "حسابي",
    "help": "طريقة الاستخدام",
    "support": "حل المشاكل",
    "stats": "إحصائيات البوت",
    "users": "المستخدمون",
    "ban": "حظر مستخدم",
    "unban": "فتح مستخدم",
    "admins": "المشرفون",
    "maintenance": "وضع الصيانة",
    "broadcast": "إذاعة",
    "cleanup": "تنظيف الملفات",
    "video": "فيديو طريقة الاستخدام",
    "add": "إضافة",
    "remove": "إزالة",
    "list": "القائمة",
    "info": "معلوماتي",
    "files": "ملفاتي",
    "history": "سجل العمليات",
    "report": "إبلاغ",
    "improve": "تحسينات",
    "back": "الرئيسية",
    "cancel": "إلغاء",
    "category": "القسم",
    "setting": "الإعداد",
    "change": "تغيير",
    "export": "تصدير",
    "clear": "حذف",
    "reports": "رسائل المشاكل",
    "image": "صورة الترحيب",
    "texts": "تعديل النصوص",
    "welcome": "تغيير الترحيب",
    "uid": "إزالة UID",
    "map_info": "معلومات الخرائط",
    "help_block": "شرح كتلة",
    "help_settings": "شرح تعديل إعدادات الخريطة",
    "help_skins": "شرح السكنات",
    "block": "كتلة",
    "stars": "إضافة نجوم",
    "likes": "إضافة إعجابات",
    "subs": "إضافة اشتراكات",
    "codes": "أكواد",
    "mystats": "إحصائيات حسابي",
}

def admin_emoji_kb():
    rows=[]
    keys=list(EMOJI_NAMES)
    for i in range(0,len(keys),2):
        a=keys[i]; row=[emoji_button(EMOJI_NAMES[a], f"emoji:pick:{a}", a)]
        if i+1<len(keys):
            b=keys[i+1]; row.append(emoji_button(EMOJI_NAMES[b], f"emoji:pick:{b}", b))
        rows.append(row)
    rows.append([emoji_button(" إعادة كل الإيموجيات", "emoji:reset", "change")])
    rows.append([emoji_button(" عرض الـ IDs الحالية", "emoji:list", "list")])
    rows.append([emoji_button(" الرئيسية", "main:home", "back")])
    return InlineKeyboardMarkup(rows)

def admin_kb():
    return InlineKeyboardMarkup([
        [emoji_button("اختبار اتصال الكروب", "admin:test_group", "test")],
        [emoji_button(EMOJI_NAMES["stats"], "admin:stats", "stats"), emoji_button(EMOJI_NAMES["users"], "admin:users", "users")],
        [emoji_button(EMOJI_NAMES["ban"], "admin:ban", "ban"), emoji_button(EMOJI_NAMES["unban"], "admin:unban", "unban")],
        [emoji_button(EMOJI_NAMES["admins"], "admin:admins", "admins"), emoji_button(EMOJI_NAMES["maintenance"], "admin:maintenance", "maintenance")],
        [emoji_button(EMOJI_NAMES["reports"], "admin:reports", "reports"), emoji_button(EMOJI_NAMES["video"], "admin:video", "video")],
        [emoji_button("شروحات الاستخدام", "admin:help_videos", "video"), emoji_button("إدارة الكتلة", "admin:block", "block")],
        [emoji_button(EMOJI_NAMES["broadcast"], "admin:broadcast", "broadcast"), emoji_button(EMOJI_NAMES["cleanup"], "admin:cleanup", "cleanup")],
        [emoji_button(EMOJI_NAMES["change"], "admin:emojis", "change"), emoji_button(EMOJI_NAMES["welcome"], "admin:welcome", "welcome")],
        [emoji_button(" إدارة أكواد النجوم", "admin:star_codes", "codes")],
        [emoji_button(EMOJI_NAMES["back"], "main:home", "back")]
    , [plain_button("إضافة نقاط لمستخدم", callback_data="admin:add_points")]])

def admin_stats_text():
    total = len(USERS)
    blocked = sum(1 for u in USERS.values() if u.get("blocked"))
    active = total - blocked
    messages = sum(int(u.get("messages", 0)) for u in USERS.values())
    return (
        "📊 <b>إحصائيات البوت</b>\n\n"
        f"👥 إجمالي المستخدمين: <b>{total}</b>\n"
        f"🟢 المستخدمون المسموحون: <b>{active}</b>\n"
        f"🚫 المحظورون: <b>{blocked}</b>\n"
        f"💬 إجمالي الرسائل المسجلة: <b>{messages}</b>"
    )

def users_text():
    if not USERS:
        return "👥 لا يوجد مستخدمون مسجلون بعد."
    lines = ["👥 <b>آخر المستخدمين</b>\n"]
    for u in list(USERS.values())[-30:][::-1]:
        status = "🚫 محظور" if u.get("blocked") else "🟢"
        uid = html.escape(str(u.get("id", "")))
        name = html.escape(str(u.get("name", "")))
        username = html.escape("@" + str(u.get("username"))) if u.get("username") else "بدون يوزر"
        lines.append(f"{status} <code>{uid}</code> — {name} — {username}")
    return "\n".join(lines)


def meta(name):
    return next((m for m in METADATA if m["Name"]==name),None)
def name(n):
    if n in TRANSLATIONS:return TRANSLATIONS[n]
    return re.sub(r"(?<!^)([A-Z])",r" \1",n)
def settings(msg):
    if not msg.ShahGCreator.settings:
        msg.ShahGCreator.settings.add()
    return msg.ShahGCreator.settings[0].settings
def find(st,sid):
    return next((x for x in st if x.id==sid),None)
def val(s,m):
    if m["Type"]=="boolean": return "مفعّل ✅" if s.enable else "معطّل ❌"
    return str(s.ratio if m["Type"]=="float" else s.value)

def cats_kb():
    keys=list(CATEGORY_MAPPING)
    rows=[]
    for i in range(0,len(keys),2):
        rows.append([emoji_button(keys[i],f"cat:{i}","category")] +
                    ([emoji_button(keys[i+1],f"cat:{i+1}","category")] if i+1<len(keys) else []))
    rows += [[emoji_button(" تصدير المشروع","export","export")],
             [emoji_button(" حذف الملف الحالي","clear","clear")]]
    return InlineKeyboardMarkup(rows)

def sets_kb(ci):
    rows=[]
    for n in list(CATEGORY_MAPPING.values())[ci]:
        m=meta(n)
        if m: rows.append([emoji_button("️ "+name(n),f"set:{m['ID']}:{ci}","setting")])
    rows.append([emoji_button("️ الأقسام","back","back")])
    return InlineKeyboardMarkup(rows)


