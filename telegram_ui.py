async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    if not is_admin(user.id):
        await update.message.reply_text("⛔ هذا الأمر للمالك فقط.")
        return
    context.user_data.pop("admin_action", None)
    await update.message.reply_text(
        "👑 <b>لوحة تحكم المالك</b>\n\nاختر العملية:",
        reply_markup=admin_kb(), parse_mode="HTML"
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    is_new = str(user.id) not in USERS
    referrer_id = parse_referrer(update) if is_new else None
    register_user(user)
    if maintenance_enabled() and user.id != ADMIN_ID:
        await update.message.reply_text(maintenance_notice(), parse_mode="HTML")
        return
    if is_new and referrer_id:
        set_referral_on_new_user(user.id, referrer_id)
    # أي مستخدم يدخل من رابط دعوة يجب أن يحل تحققاً رياضياً بسيطاً قبل التفعيل.
    if referral_pending(user.id):
        question = create_math_captcha(user.id)
        context.user_data["await_referral_captcha"] = True
        await update.message.reply_text(
            "🛡️ <b>تحقق سريع</b>\n\n"
            "لإكمال الدخول عبر رابط الدعوة، حل المسألة التالية:\n\n"
            f"🧮 <b>{question} = ؟</b>\n\n"
            "أرسل الناتج فقط.",
            parse_mode="HTML"
        )
        return
    if is_new and user.id != ADMIN_ID:
        try:
            username = f"@{user.username}" if user.username else "بدون يوزر"
            await context.bot.send_message(chat_id=ADMIN_ID, text=(
                "عضو جديد دخل البوت\n\n"
                f"الاسم: {user.full_name}\n"
                f"اليوزر: {username}\n"
                f"الآيدي: {user.id}\n"
                f"إجمالي المستخدمين: {len(USERS)}"
            ))
        except Exception:
            logging.exception("new user notification failed")
    if is_blocked(user.id) and not is_admin(user.id):
        await update.message.reply_text(" تم حظرك من استخدام البوت.")
        return
    # Keep only one main menu message per user.
    old_menu_id = USERS.get(str(user.id), {}).get("menu_message_id")
    if old_menu_id:
        try:
            await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=int(old_menu_id))
        except Exception:
            pass
    dpts=stars_core.load_data(); upts=stars_core.get_user(dpts,user.id); upts["name"]=user.full_name or ""; upts["username"]=user.username or ""; stars_core.save_data(dpts)
    welcome=WELCOME_TEXT.format(user_id=user.id)+f"\n | <b>نقاطك :</b> <code>{upts.get('points',0)}</code>"
    sent = await update.message.reply_text(welcome,reply_markup=main_menu_kb(),parse_mode="HTML")
    USERS[str(user.id)]["menu_message_id"] = sent.message_id
    save_users()

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    s=SESSIONS.pop(update.effective_chat.id,None)
    if s and s.get("dir"): shutil.rmtree(s["dir"],ignore_errors=True)
    await update.message.reply_text("🗑 تم إلغاء العملية.")

def main_menu_kb():
    return InlineKeyboardMarkup([
        [emoji_button("تعديل إعدادات الخريطة", "main:settings", "settings"), emoji_button("قسم السكنات", "main:skins", "skins")],
        [emoji_button("حسابي", "main:account", "account")],
        [emoji_button("معلومات خريطة", "main:map_info", "map_info"), emoji_button("إزالة UID", "main:uid", "uid")],
        [emoji_button("إضافة نجوم", "main:stars", "stars")],
        [emoji_button("كتلة", "main:block", "block"), emoji_button("طريقة الاستخدام", "main:help", "help")],
        [emoji_button("حل مشاكل", "main:support", "support")],
    ])

def home_button():
    return InlineKeyboardMarkup([[emoji_button(" الرئيسية","main:home","back")]])

def help_menu():
    # طريقة الاستخدام: 6 أقسام
    return InlineKeyboardMarkup([
        [emoji_button("معلومات الخريطة", "guide:map_info", "help_map_info"),
         emoji_button("إضافة نجوم", "guide:stars", "help_stars")],
        [emoji_button("إزالة UID", "guide:uid", "uid"),
         emoji_button("شرح كتلة", "guide:block", "help_block")],
        [emoji_button("تعديل إعدادات الخريطة", "guide:settings", "help_settings"),
         emoji_button("السكنات", "guide:skins", "help_skins")],
        [emoji_button("الرئيسية", "main:home", "back")]
    ])

def guide_text(key):
    guides = {
        "map_info": (
            "🗺️ <b>طريقة استخدام معلومات الخريطة</b>\n\n"
            "1️⃣ اضغط زر <b>معلومات الخريطة</b>.\n"
            "2️⃣ أرسل رمز الخريطة.\n"
            "3️⃣ سيعرض لك البوت معلومات الخريطة المتوفرة."
        ),
        "stars": (
            " <b>طريقة استخدام إضافة نجوم</b>\n\n"
            "1️⃣ افتح <b>إضافة نجوم</b>.\n"
            "2️⃣ راجع رصيد نقاطك.\n"
            "3️⃣ اختر إضافة إعجابات أو إضافة اشتراكات.\n"
            "4️⃣ يمكنك استخدام الأكواد لإضافة نقاط إلى حسابك."
        ),
        "uid": (
            "🆔 <b>طريقة استخدام إزالة UID</b>\n\n"
            "1️⃣ اضغط <b>إزالة UID</b>.\n"
            "2️⃣ أرسل ملف <code>.bytes</code>.\n"
            "3️⃣ سيحذف البوت UID من الملف ويرسل لك الملف المعدل."
        ),
        "block": (
            "🧱 <b>طريقة استخدام الكتلة</b>\n\n"
            "1️⃣ اضغط <b>كتلة</b> من الرئيسية.\n"
            "2️⃣ أرسل ملف الكتلة المطلوب حسب التعليمات.\n"
            "3️⃣ انتظر معالجة الملف ثم استلم النتيجة."
        ),
        "settings": (
            "⚙️ <b>طريقة استخدام تعديل إعدادات الخريطة</b>\n\n"
            "1️⃣ اضغط <b>تعديل إعدادات الخريطة</b>.\n"
            "2️⃣ أرسل ملف المشروع بصيغة <code>.bytes</code>.\n"
            "3️⃣ اختر القسم والإعداد الذي تريد تعديله.\n"
            "4️⃣ بعد الانتهاء استلم الملف المعدل."
        ),
        "skins": (
            "👕 <b>طريقة استخدام السكنات</b>\n\n"
            "1️⃣ اضغط <b>قسم السكنات</b>.\n"
            "2️⃣ جهز الملفات المطلوبة داخل ملف ZIP.\n"
            "3️⃣ ارفع ملف ZIP وانتظر الفحص والمعالجة.\n"
            "4️⃣ إذا كان ملف مطلوب ناقصًا سيخبرك البوت باسم الملف الناقص."
        )
    }
    return guides[key]

def admin_help_videos_kb():
    rows=[]
    for key, label in (("block","شرح كتلة"),("settings","تعديل إعدادات الخريطة"),("skins","سكنات")):
        rows.append([emoji_button("إضافة/تغيير " + label, f"admin:help_video:{key}", "video")])
    rows.append([emoji_button("حذف شرح", "admin:help_delete", "clear")])
    rows.append([emoji_button("الرئيسية", "admin:back", "back")])
    return InlineKeyboardMarkup(rows)

def support_menu():
    return InlineKeyboardMarkup([
        [emoji_button(" إبلاغ","support:report","report"),
         emoji_button(" إرسال تحسينات","support:improve","improve")],
        [emoji_button(" الرئيسية","main:home","back")]
    ])

def report_attach_menu():
    return InlineKeyboardMarkup([
        [plain_button("️ رفع مع صورة",callback_data="support:photo"),
         plain_button(" عدم رفع",callback_data="support:no_photo")],
        [emoji_button(" إلغاء","support:cancel","cancel")]
    ])


