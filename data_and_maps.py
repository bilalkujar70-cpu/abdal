# ---------- Independent 5-minute feature cooldowns ----------
FEATURE_COOLDOWN_SECONDS = 5 * 60
FEATURE_COOLDOWNS = {}

def cooldown_remaining(user_id, feature):
    now = asyncio.get_running_loop().time()
    last = FEATURE_COOLDOWNS.get((int(user_id), feature), 0)
    return max(0, int(FEATURE_COOLDOWN_SECONDS - (now - last)))

def set_feature_cooldown(user_id, feature):
    FEATURE_COOLDOWNS[(int(user_id), feature)] = asyncio.get_running_loop().time()

def cooldown_text(user_id, feature):
    remaining = cooldown_remaining(user_id, feature)
    if remaining <= 0:
        return None
    m, sec = divmod(remaining, 60)
    return f"⏳ انتظر <b>{m} دقيقة و{sec} ثانية</b> قبل استخدام هذه الميزة مرة أخرى."

def feature_description(feature):
    return {
        "settings": "⚙️ <b>تعديل إعدادات الخريطة</b>\n\nأرسل ملف المشروع بصيغة <code>.bytes</code>، وبعدها اختر القسم والإعداد الذي تريد تعديله.",
        "skins": "👕 <b>السكنات</b>\n\nارفع ملف ZIP يحتوي الملفات المطلوبة، وسيقوم البوت بفحصها وتجهيزها.",
        "map_info": "🗺️ <b>معلومات الخريطة</b>\n\nأرسل رمز الخريطة، وسيعرض لك البوت المعلومات المتوفرة عنها.",
        "uid": "🆔 <b>إزالة UID</b>\n\nأرسل ملف <code>.bytes</code>، وسيحاول البوت إزالة UID ثم يرسل الملف المعدل.",
        "stars": " <b>إضافة نجوم</b>\n\nاستخدم نقاطك لإضافة الإعجابات أو الاشتراكات، أو استبدل كودًا لإضافة نقاط إلى رصيدك.",
    }.get(feature, "")

VIDEO_FILE = BASE / "help_video.json"
REPORTS_FILE = BASE / "reports.json"
BLOCK_FILE = BASE / "block_file.json"
HELP_VIDEOS_FILE = BASE / "help_videos.json"
try:
    SAVED_BLOCK = json.loads(BLOCK_FILE.read_text(encoding="utf-8")) if BLOCK_FILE.exists() else {}
except Exception:
    SAVED_BLOCK = {}
try:
    SAVED_HELP_VIDEOS = json.loads(HELP_VIDEOS_FILE.read_text(encoding="utf-8")) if HELP_VIDEOS_FILE.exists() else {}
except Exception:
    SAVED_HELP_VIDEOS = {}

def save_block():
    BLOCK_FILE.write_text(json.dumps(SAVED_BLOCK, ensure_ascii=False, indent=2), encoding="utf-8")

def save_help_videos():
    HELP_VIDEOS_FILE.write_text(json.dumps(SAVED_HELP_VIDEOS, ensure_ascii=False, indent=2), encoding="utf-8")
try:
    SAVED_HELP_VIDEO = json.loads(VIDEO_FILE.read_text(encoding="utf-8")) if VIDEO_FILE.exists() else {}
except Exception:
    SAVED_HELP_VIDEO = {}
try:
    REPORTS = json.loads(REPORTS_FILE.read_text(encoding="utf-8")) if REPORTS_FILE.exists() else {}
except Exception:
    REPORTS = {}
def save_help_video():
    VIDEO_FILE.write_text(json.dumps(SAVED_HELP_VIDEO, ensure_ascii=False, indent=2), encoding="utf-8")
def save_reports():
    REPORTS_FILE.write_text(json.dumps(REPORTS, ensure_ascii=False, indent=2), encoding="utf-8")

WELCOME_FILE = BASE / "welcome_config.json"
DEFAULT_WELCOME = (
    '<tg-emoji emoji-id="5465196621161606098">✨</tg-emoji> <b>اهـلاً بك في بوت عبودي التوب - Aboudi TOP</b>\n'
    '<tg-emoji emoji-id="5404666019266467874">🛠️</tg-emoji> <b>البوت مختص لتعديل اعدادات الخريطة وتفعيل سكنات</b>\n'
    '<tg-emoji emoji-id="5465166573570401247">⚡</tg-emoji> <b>سارع بتجربة أسرع</b>\n'
    '<tg-emoji emoji-id="5465423515693914416">🆔</tg-emoji> | <b>ايديك :</b> <code>{user_id}</code>'
)
try:
    WELCOME_TEXT = json.loads(WELCOME_FILE.read_text(encoding="utf-8")).get("text", DEFAULT_WELCOME) if WELCOME_FILE.exists() else DEFAULT_WELCOME
except Exception:
    WELCOME_TEXT = DEFAULT_WELCOME

def save_welcome():
    WELCOME_FILE.write_text(json.dumps({"text": WELCOME_TEXT}, ensure_ascii=False, indent=2), encoding="utf-8")

# ---------- EXTRA TOOLS: UID remover + map information ----------
ALL_REGIONS = ["ME", "IND", "ID", "BR", "VN", "TH", "CIS", "BD", "PK", "SG", "SAC", "TW"]
MAP_STATES = {}

def remove_uid_pattern(data: bytes):
    buffer = bytearray(data)
    index = -1
    for i in range(len(buffer) - 7, -1, -1):
        if buffer[i] == 0x38 and buffer[i + 6] == 0x42:
            index = i
            break
    if index == -1:
        return data, False
    new_buf = bytearray(len(buffer) - 4)
    new_buf[:index] = buffer[:index]
    new_buf[index:index + 3] = bytes([0x38, 0x00, 0x42])
    new_buf[index + 3:] = buffer[index + 7:]
    return bytes(new_buf), True

def is_valid_map_data(workshop):
    name = workshop.get("workshop_name", "")
    if not name or name == "غير معروف" or len(name) < 2:
        return False
    return True

def get_map_info(map_code):
    device_id = "4e93e5106b39e1902e24d1ba2f17c709"
    for region in ALL_REGIONS:
        try:
            url = f"https://mapshare.freefiremobile.com/api/info?lang=en&region={region}&map_code=%23{map_code}&device_id={device_id}"
            response = rq.get(url, timeout=10, verify=False)
            if response.status_code != 200: continue
            data = response.json()
            if data.get("code") != 0 or not data.get("data"): continue
            workshop = data["data"].get("workshop_code_info", {})
            if not is_valid_map_data(workshop): continue
            tag_mapping = {4:"سولو",5:"دو",6:"تريو",7:"سكواد",8:"فرق 5",9:"فرق 6",10:"ذخيرة غير محدودة",11:"تحويل EP سريع",12:"انكماش سريع",13:"انكماش متأخر",14:"منطقة صغيرة",18:"مهارات غير محدودة",19:"فريق واحد",20:"وضع البقاء",21:"العدوى",23:"اختبئ وابحث",24:"متعدد المستويات",26:"جدران جلو غير محدودة",27:"قنابل غير محدودة",28:"الجميع للجميع",29:"معركة أسلحة",30:"ملك الأسلحة",31:"إعادة النشر",32:"قناص",33:"بقاء",34:"فردي",35:"رعب",36:"عادي",37:"سهل",38:"متوسط",39:"صعب",40:"تحدي عالي",41:"هروب",42:"VIP",43:"مصادر مخصصة",44:"ألغاز",45:"سباقات",46:"موسيقى",47:"MOBA",48:"مغامرة",49:"صيد الزومبي",50:"PvP",51:"لعبة حفلات",52:"معركة فرق",53:"دفاع بالأبراج",54:"تدريب"}
            tags = ", ".join(tag_mapping[t] for t in workshop.get("tags", []) if t in tag_mapping) or "لا يوجد تصنيف"
            state_text = {0:"غير منشور",1:"منشور",2:"قيد المراجعة",3:"مرفوض"}.get(workshop.get("state",0),"غير معروف")
            mode = {0:"مخصص",1:"Wipe Out",2:"Points Grab",3:"Parkour",4:"Wipe Out",5:"Points Grab",6:"Parkour",7:"Rush",8:"Endurance",10:"اختبئ وابحث",11:"Contest Canvas",12:"Clash Squad",13:"الجميع للجميع",14:"First-Person",15:"Mini Parkour"}.get(workshop.get("mode_template_id",0),"غير معروف")
            return {"name":workshop.get("workshop_name","غير معروف"),"desc":workshop.get("workshop_desc","لا يوجد وصف"),"image":workshop.get("map_cover_url",""),"likes":workshop.get("like_count",0),"subs":workshop.get("subscribe_count",0),"creator_level":workshop.get("creator_level",0),"team_count":workshop.get("team_count",0),"round_count":workshop.get("round_count",0),"min_time":workshop.get("min_est_play_time",0),"max_time":workshop.get("max_est_play_time",0),"state_text":state_text,"mode":mode,"tags":tags,"region":region}, None
        except Exception:
            continue
    return None, "❌ رمز الخريطة غير صحيح، تأكد من الكود وأعد المحاولة"

def format_map_info(info):
    return (f"<b>🗺️ معلومات الخريطة</b>\n{'─'*30}\n\n"
            f"<b> الاسم:</b> {info['name']}\n<b> مستوى المنشئ:</b> {info['creator_level']}\n"
            f"<b>📝 الوصف:</b> {info['desc'][:150]}{'...' if len(info['desc']) > 150 else ''}\n\n"
            f"<b>❤️ الإعجابات:</b> {info['likes']}\n<b>📥 الاشتراكات:</b> {info['subs']}\n"
            f"<b>🏷️ التصنيفات:</b> {info['tags']}\n\n<b>👥 عدد الفرق:</b> {info['team_count']}\n"
            f"<b>🎮 نمط اللعبة:</b> {info['mode']}\n<b>🔄 عدد الجولات:</b> {info['round_count']}\n"
            f"<b>⏱️ الوقت المتوقع:</b> {info['min_time']} - {info['max_time']} ثانية\n"
            f"<b>📊 الحالة:</b> {info['state_text']}\n<b>📍 المنطقة:</b> {info['region']}")

