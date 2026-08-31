async def callbacks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q=update.callback_query
    await q.answer()
    chat=q.message.chat.id
    data=q.data
    user=update.effective_user
    register_user(user)
    if is_blocked(user.id) and not is_admin(user.id):
        await q.edit_message_text("🚫 تم حظرك من استخدام البوت.")
        return
    s=SESSIONS.get(chat)

    if maintenance_enabled() and user.id != ADMIN_ID and not data.startswith("admin:"):
        await q.answer("🔧 البوت في وضع الصيانة حالياً", show_alert=True)
        return
    if data=="main:stars":
        cd=cooldown_text(user.id,"stars")
        if cd:
            await q.edit_message_text(cd,reply_markup=home_button(),parse_mode="HTML"); return
        t,k=stars_menu(user); await q.edit_message_text(t+"\n\n📌 <b>طريقة الاستخدام:</b> اختر الإعجابات أو الاشتراكات ثم أدخل العدد والمنطقة وكود الخريطة.",reply_markup=k,parse_mode="HTML"); return
    if data=="publish:earn":
        await q.answer()
        await q.edit_message_text(' انشر واربح مع عبودي التوب \n\n المكافأة:\n️ كل 1,000 مشاهدة = 500 نقطة \n\n البوت: @Abouditop1bot\n️ الهاشتاك المطلوب: #Abouditop1bot\n\n━━━━━━━━━━━━━━\n\n طريقة النشر:\n\n تيليجرام\nانشر منشور جديد أو أعد توجيه المنشور، وأضف في نهاية المنشور:\n#Abouditop1bot\nثم انشر رابط البوت:\n@Abouditop1bot\n\n فيسبوك\nأنشئ منشورًا جديدًا، اكتب عن البوت، ثم أضف:\n#Abouditop1bot\nوأرفق رابط البوت أو اكتب @Abouditop1bot.\n\n إنستغرام\nانشر صورة أو فيديو عن البوت، وفي وصف المنشور (Caption) أضف:\n#Abouditop1bot\nثم ضع رابط البوت في المكان المناسب.\n\n تيك توك\nانشر فيديو عن البوت، وفي وصف الفيديو أضف:\n#Abouditop1bot\nويمكنك ذكر:\n@Abouditop1bot\n\n▶️ يوتيوب\nانشر فيديو عن البوت، وفي وصف الفيديو أضف:\n#Abouditop1bot\nواكتب رابط البوت أيضًا.\n\n X / تويتر\nاكتب منشورًا عن البوت، وأضف في نهاية المنشور:\n#Abouditop1bot\nثم أرسل المنشور.\n\n━━━━━━━━━━━━━━\n\n بعد النشر:\n كلما زادت المشاهدات على منشورك، زادت نقاطك.\n\n 1,000 مشاهدة = 500 نقطة\n\n️ يجب أن يكون المنشور عامًا والمشاهدات حقيقية وطبيعية.\n المشاهدات الوهمية أو التلاعب قد يؤدي إلى إلغاء النقاط.\n\n انشر الآن وابدأ بجمع النقاط!\n\n @Abouditop1bot\n#Abouditop1bot', reply_markup=home_button(), parse_mode="HTML")
        return
    if data=="stars:buy":
        await q.edit_message_text(
            " <b>شراء النقاط بالنجوم</b>\n\n"
            "اختر الباقة التي تريد شراءها:",
            reply_markup=stars_buy_menu(),
            parse_mode="HTML"
        )
        return

    if data.startswith("stars:buy:"):
        try:
            points=int(data.split(":",2)[2])
            stars=STAR_POINT_PACKAGES.get(points)
        except Exception:
            points=0
            stars=None

        if not stars:
            await q.answer("❌ الباقة غير متاحة.", show_alert=True)
            return

        try:
            await send_points_invoice(context, chat, user.id, points, stars)
        except Exception:
            logging.exception("could not send Stars invoice")
            await q.answer("❌ تعذر فتح الدفع حالياً.", show_alert=True)
        return
    if data=="stars:stats":
        _,u=sync_points_user(user)
        me = await context.bot.get_me()
        link = referral_link(me.username, user.id)
        successful = int(u.get("successful_referrals", 0))
        t=(
            f"📊 <b>إحصائيات حسابي</b>\n\n"
            f"💰 النقاط: <b>{u.get('points',0)}</b>\n"
            f"📥 الاشتراكات: <b>{u.get('total_subs',0)}</b>\n"
            f"👥 الدعوات الناجحة: <b>{successful}</b>\n\n"
            f"🔗 <b>رابط دعوتك:</b>\n<code>{link}</code>"
        )
        await q.edit_message_text(t,reply_markup=home_button(),parse_mode="HTML")
        return
    if data=="stars:daily":
        ok, value = claim_daily_reward(user.id)
        if ok:
            await q.edit_message_text(
                f" <b>تم استلام الهدية اليومية</b>\n\n تمت إضافة <b>{DAILY_REWARD_POINTS}</b> نقطة.\n رصيدك الآن: <b>{value}</b>",
                reply_markup=home_button(), parse_mode="HTML")
        else:
            _, remain = daily_reward_status(user.id)
            await q.edit_message_text(
                f"⏳ <b>الهدية اليومية غير متاحة الآن</b>\n\nتقدر تستلمها بعد: <b>{remain}</b>",
                reply_markup=home_button(), parse_mode="HTML")
        return
    if data=="stars:codes":
        context.user_data["redeem_stars"]=True; await q.edit_message_text("🔑 <b>استبدال كود</b>\n\nأرسل الكود الآن:",reply_markup=home_button(),parse_mode="HTML"); return
    if data == "stars:sub":
        context.user_data["stars_action"]="subscribe"; context.user_data["stars_step"]="amount"; await q.edit_message_text("🔢 <b>أرسل عدد النقاط:</b>\n\n1 نقطة = 1 عملية",parse_mode="HTML",reply_markup=home_button()); return
    if data == "stars:long_sub":
        context.user_data["long_sub_step"]="amount"
        await q.edit_message_text("🔢 <b>إضافة اشتراكات رمز طويل</b>\n\nأرسل عدد النقاط:\n1 نقطة = 1 عملية",parse_mode="HTML",reply_markup=home_button())
        return
    if data.startswith("longsub:region:"):
        context.user_data["long_sub_region"]=data.split(":",2)[2]
        context.user_data["long_sub_step"]="map"
        await q.edit_message_text("🔑 <b>أرسل رمز الخريطة الطويل الآن:</b>\n\nمثال: <code>#FREEFIRE4BF301D023908082FC89525F539459CC7825</code>",parse_mode="HTML",reply_markup=home_button())
        return
    if data.startswith("stars:region:"):
        context.user_data["stars_region"]=data.split(":",2)[2]; context.user_data["stars_step"]="map"; await q.edit_message_text("🗺️ أرسل كود الخريطة الآن:",reply_markup=home_button()); return

    if data == "main:rewards":
        await q.edit_message_text(
            "🎁 <b>طرق جمع النقاط</b>\n\nاختر الطريقة التي تريدها:",
            reply_markup=rewards_menu(), parse_mode="HTML")
        return
    if data == "reward:challenge":
        question, _ = daily_challenge_question()
        data2 = stars_core.load_data()
        uu = stars_core.get_user(data2, user.id)
        if uu.get("daily_challenge_day") == _day_key():
            await q.edit_message_text("🧩 <b>تحدي اليوم</b>\n\n✅ أكملت تحدي اليوم بالفعل.", reply_markup=home_button(), parse_mode="HTML")
            return
        context.user_data["await_daily_challenge"] = True
        await q.edit_message_text(
            f"🧩 <b>تحدي اليوم</b>\n\n🧮 <b>{question} = ؟</b>\n\nأرسل الإجابة فقط.",
            reply_markup=home_button(), parse_mode="HTML")
        return
    if data == "reward:spin":
        ok, reward, remain = claim_daily_spin(user.id)
        if ok:
            await qualify_referral_and_notify(context, user.id)
            await q.edit_message_text(
                f"🎰 <b>Spin اليوم</b>\n\n🎉 ربحت <b>{reward}</b> نقطة!\n💰 رصيدك: <b>{stars_core.get_user(stars_core.load_data(), user.id).get('points',0)}</b>",
                reply_markup=home_button(), parse_mode="HTML")
        else:
            await q.edit_message_text(
                f"⏳ <b>Spin غير متاح حالياً</b>\n\nارجع بعد: <b>{remain}</b>",
                reply_markup=home_button(), parse_mode="HTML")
        return
    if data == "reward:secret":
        context.user_data["await_daily_secret"] = True
        await q.edit_message_text(
            "🕵️ <b>الكود السري اليومي</b>\n\nأرسل الكود السري الذي حصلت عليه.\n"
            f"👥 الحد: <b>{DAILY_SECRET_MAX_USERS}</b> مستخدم\n🎁 الجائزة: <b>{DAILY_SECRET_REWARD}</b> نقطة",
            reply_markup=home_button(), parse_mode="HTML")
        return
    if data == "reward:referral":
        me = await context.bot.get_me()
        await q.edit_message_text(
            referral_text(user, me.username),
            reply_markup=home_button(), parse_mode="HTML")
        return

    if data == "main:uid":
        context.user_data["upload_mode"] = "remove_uid"
        await q.edit_message_text("📁 أرسل الآن ملف .bytes لإزالة UID منه.", reply_markup=home_button())
        return
    if data == "main:map_info":
        MAP_STATES[chat] = "waiting_for_map_code"
        await q.edit_message_text("🗺️ أرسل رمز الخريطة الآن.\nمثال: #K15M53", reply_markup=home_button())
        return
    if data == "main:block":
        file_id=SAVED_BLOCK.get("file_id")
        if not file_id:
            await q.edit_message_text("ميزة الكتلة غير متوفرة حالياً.", reply_markup=home_button())
            return
        try:
            await context.bot.send_document(chat_id=chat, document=file_id, caption="ملف الكتلة", reply_markup=home_button())
        except Exception:
            await q.edit_message_text("تعذر إرسال ملف الكتلة حالياً.", reply_markup=home_button())
        return

    # Owner-only administration
    if data.startswith("admin:"):
        # Admin navigation is independent from the previous user section.
        MAP_STATES.pop(chat, None)
        for k in ("upload_mode", "await_skins", "stars_step", "stars_amount", "stars_action", "stars_region", "redeem_stars", "report_wait_text", "report_kind"):
            context.user_data.pop(k, None)
        if not is_admin(user.id):
            await q.answer("⛔ للمالك فقط", show_alert=True)
            return
        if data=="admin:maintenance":
            enabled = not maintenance_enabled()
            set_maintenance(enabled)
            status = "🟢 مفعّل" if enabled else "🔴 متوقف"
            await q.edit_message_text(
                f"🔧 <b>وضع الصيانة</b>\n\nالحالة الحالية: {status}",
                reply_markup=admin_kb(), parse_mode="HTML")
            return
        if data=="admin:admins":
            await q.edit_message_text(
                "👑 <b>إدارة المشرفين</b>\n\n"
                f"المالك الرئيسي: <code>{ADMIN_ID}</code>\n\n"
                "صلاحيات الإدارة الحالية مخصصة للمالك الرئيسي.",
                reply_markup=admin_kb(), parse_mode="HTML")
            return
        if data=="admin:add_points":
            context.user_data["admin_action"] = "add_points_id"
            await q.edit_message_text("إضافة نقاط لمستخدم\n\nأرسل ID المستخدم:")
            return
        if data=="admin:test_group":
            ok, err = await test_usage_group(context, user.id)
            if ok:
                await q.answer("تم إرسال رسالة الاختبار للكروب", show_alert=True)
            else:
                await q.answer("فشل الإرسال: " + err[:180], show_alert=True)
            return
        if data=="admin:stats":
            await q.edit_message_text(admin_stats_text(), reply_markup=admin_kb(), parse_mode="HTML")
            return
        if data=="admin:users":
            await q.edit_message_text(users_text(), reply_markup=admin_kb(), parse_mode="HTML")
            return
        if data=="admin:ban":
            context.user_data["admin_action"]="ban"
            await q.edit_message_text("🚫 أرسل ID المستخدم الذي تريد حظره:")
            return
        if data=="admin:unban":
            context.user_data["admin_action"]="unban"
            await q.edit_message_text("🔓 أرسل ID المستخدم الذي تريد فتحه:")
            return
        if data=="admin:reports":
            if not REPORTS:
                await q.edit_message_text("رسائل المشاكل\n\nلا توجد رسائل حالياً.", reply_markup=admin_kb())
                return
            rows=[]
            for rid,r in list(REPORTS.items())[-20:]:
                status=r.get("status","جديدة")
                label=f"{r.get('kind','إبلاغ')} | {r.get('user_id')} | {status}"
                rows.append([plain_button(label, callback_data=f"admin:report:{rid}")])
            rows.append([emoji_button(EMOJI_NAMES["back"],"admin:back","back")])
            await q.edit_message_text("رسائل المشاكل\n\nاختر رسالة:", reply_markup=InlineKeyboardMarkup(rows))
            return
        if data.startswith("admin:report:"):
            rid=data.split(":",2)[2]; r=REPORTS.get(rid)
            if not r:
                await q.answer("الرسالة غير موجودة", show_alert=True); return
            await q.edit_message_text(
                f"رسالة مشكلة\n\nالمستخدم: {r.get('user_id')}\nالنوع: {r.get('kind','إبلاغ')}\nالحالة: {r.get('status','جديدة')}\n\n{r.get('text','')}",
                reply_markup=InlineKeyboardMarkup([
                    [plain_button("رد",callback_data=f"reply_report:{rid}"), plain_button("تم الحل",callback_data=f"report:done:{rid}")],
                    [plain_button("حذف",callback_data=f"report:delete:{rid}")],
                    [emoji_button(EMOJI_NAMES["back"],"admin:reports","back")]
                ]))
            return
        if data=="admin:star_codes":
            await q.edit_message_text("🔑 <b>إدارة أكواد النجوم</b>\n\n"+codes_text(),reply_markup=InlineKeyboardMarkup([
                [emoji_button(" إنشاء كود","admin:star_new","add"),emoji_button(" حذف كود","admin:star_del","remove")],
                [emoji_button(" سجل استخدام الأكواد","admin:star_log","stats")],
                [emoji_button(" رجوع","admin:back","back")]
            ]),parse_mode="HTML"); return
        if data=="admin:star_log":
            data_codes=stars_core.load_data().get("codes",{})
            lines=["🧾 <b>سجل استخدام الأكواد</b>"]
            any_log=False
            for c, info in data_codes.items():
                if not isinstance(info, dict):
                    continue
                for rec in info.get("redemptions",[])[-50:]:
                    any_log=True
                    uname=f"@{rec.get('username')}" if rec.get("username") else "بدون يوزر"
                    lines.append(
                        f"🔑 <code>{c}</code>\n"
                        f"👤 {rec.get('name','')} | {uname}\n"
                        f"🆔 <code>{rec.get('user_id')}</code>\n"
                        f" {rec.get('points',0)} |  {rec.get('time','')}"
                    )
            if not any_log:
                lines.append("\nلا توجد استخدامات مسجلة.")
            await q.edit_message_text("\n\n".join(lines), reply_markup=admin_kb(), parse_mode="HTML")
            return
        if data=="admin:star_new":
            context.user_data["admin_action"]="star_points"; context.user_data["generated_code"]=make_star_code(); await q.edit_message_text(" أرسل عدد النقاط التي يعطيها الكود:"); return
        if data=="admin:star_del":
            context.user_data["admin_action"]="star_delete"; await q.edit_message_text("🗑 أرسل الكود المراد حذفه:"); return
        if data=="admin:video":
            context.user_data["admin_action"]="help_video"
            await q.edit_message_text("أرسل فيديو طريقة الاستخدام الآن.\n\nسيتم استبدال الفيديو القديم تلقائياً.")
            return
        if data=="admin:help_videos":
            await q.edit_message_text("🎥 شروحات طريقة الاستخدام\n\nاختر الشرح الذي تريد رفعه أو تغييره:", reply_markup=admin_help_videos_kb())
            return
        if data.startswith("admin:help_video:"):
            key=data.split(":",2)[2]
            if key not in ("block","settings","skins"):
                return
            context.user_data["admin_action"]="help_video:"+key
            await q.edit_message_text("أرسل فيديو الشرح الآن.\nسيتم حفظه واستبدال القديم تلقائياً.", reply_markup=InlineKeyboardMarkup([[emoji_button("إلغاء","admin:help_videos","cancel")]]))
            return
        if data=="admin:help_delete":
            SAVED_HELP_VIDEOS.clear(); save_help_videos()
            await q.edit_message_text("تم حذف جميع شروحات طريقة الاستخدام.", reply_markup=admin_help_videos_kb())
            return
        if data=="admin:block":
            await q.edit_message_text("🧱 إدارة الكتلة\n\nارفع ملف الكتلة لتفعيله.\nرفع ملف جديد يستبدل الملف القديم.", reply_markup=InlineKeyboardMarkup([
                [emoji_button("رفع/تغيير ملف الكتلة","admin:block_upload","add")],
                [emoji_button("حذف ملف الكتلة","admin:block_delete","clear")],
                [emoji_button("الرئيسية","admin:back","back")]
            ]))
            return
        if data=="admin:block_upload":
            context.user_data["admin_action"]="block_upload"
            await q.edit_message_text("أرسل الآن ملف الكتلة كملف Document.")
            return
        if data=="admin:block_delete":
            SAVED_BLOCK.clear(); save_block()
            await q.edit_message_text("تم حذف ملف الكتلة وتعطيل الزر.", reply_markup=admin_kb())
            return
        if data=="admin:welcome":
            context.user_data["admin_action"]="welcome_text"
            preview = WELCOME_TEXT.format(user_id=user.id)
            await q.edit_message_text(
                "🎨 <b>تغيير رسالة الترحيب</b>\n\n"
                "أرسل الآن نص الترحيب الجديد.\n"
                "يمكنك استخدام {user_id} لعرض آيدي المستخدم تلقائياً.\n\n"
                "<b>الترحيب الحالي:</b>\n" + preview,
                parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([[emoji_button("إلغاء", "admin:back", "cancel")]])
            )
            return
        if data=="admin:emojis":
            await q.edit_message_text("إدارة إيموجيات الأزرار\n\nاختر الزر الذي تريد تغيير إيموجيه:", reply_markup=admin_emoji_kb(), parse_mode="HTML")
            return

    if data.startswith("emoji:") and is_admin(user.id):
        parts=data.split(":")
        if data=="emoji:reset":
            CUSTOM_EMOJIS.clear(); CUSTOM_EMOJIS.update(DEFAULT_EMOJIS); save_emojis()
            await q.edit_message_text("✅ تمت إعادة جميع الإيموجيات الافتراضية.", reply_markup=admin_emoji_kb())
            return
        if data=="emoji:list":
            lines=["📋 <b>الإيموجيات الحالية</b>"]
            for k in EMOJI_NAMES:
                lines.append(f"{EMOJI_NAMES[k]}\n<code>{CUSTOM_EMOJIS.get(k,'')}</code>")
            await q.edit_message_text("\n\n".join(lines), reply_markup=admin_emoji_kb(), parse_mode="HTML")
            return
        if len(parts)==3 and parts[1]=="pick":
            key=parts[2]
            if key not in EMOJI_NAMES: return
            context.user_data["admin_action"]="emoji:"+key
            await q.edit_message_text(f" <b>{EMOJI_NAMES[key]}</b>\n\nأرسل الآن <b>Custom Emoji ID</b> الجديد.\n\nمثال:\n<code>5177431733565393227</code>", parse_mode="HTML", reply_markup=InlineKeyboardMarkup([[emoji_button(" إلغاء","admin:emojis","cancel")]]))
            return

    if data=="admin:back":
        await q.edit_message_text("لوحة تحكم المالك", reply_markup=admin_kb())
        return
    if data.startswith("report:done:") and is_admin(user.id):
        rid=data.split(":",2)[2]
        if rid in REPORTS:
            REPORTS[rid]["status"]="تم الحل"; save_reports()
        await q.edit_message_text("تم وضع الرسالة كـتم الحل.", reply_markup=admin_kb())
        return
    if data.startswith("report:delete:") and is_admin(user.id):
        rid=data.split(":",2)[2]
        REPORTS.pop(rid,None); save_reports()
        await q.edit_message_text("تم حذف رسالة المشكلة.", reply_markup=admin_kb())
        return

    if data=="main:home":
        dpts=stars_core.load_data(); upts=stars_core.get_user(dpts,user.id); await q.edit_message_text(WELCOME_TEXT.format(user_id=user.id)+f"\n | <b>نقاطك :</b> <code>{upts.get('points',0)}</code>",reply_markup=main_menu_kb(),parse_mode="HTML")
        return

    if data=="main:account":
        u=USERS.get(str(user.id),{})
        await q.edit_message_text(f"<b>حسابي</b>\n\nالاسم: {user.full_name}\nاليوزر: @{user.username if user.username else 'لا يوجد'}\nالآيدي: <code>{user.id}</code>", reply_markup=home_button(), parse_mode="HTML")
        return

    if data=="main:language":
        await q.edit_message_text("🌐 <b>اللغة</b>\n\n🇮🇶 العربية\n\nسيتم حفظ اختيار اللغة في تحديث لاحق.", reply_markup=home_button(), parse_mode="HTML")
        return

    if data=="admin:emojis":
        if is_admin(user.id):
            await q.edit_message_text("🎨 <b>إدارة إيموجيات الأزرار</b>\n\nاختر الزر الذي تريد تغيير إيموجيه:", reply_markup=admin_emoji_kb(), parse_mode="HTML")
        return

    if data=="main:settings":
        cd=cooldown_text(user.id,"settings")
        if cd:
            await q.edit_message_text(cd,reply_markup=home_button(),parse_mode="HTML"); return
        context.user_data["upload_mode"]="settings"
        await q.edit_message_text(
            feature_description("settings") + "\n\n📌 <b>طريقة الاستخدام:</b> أرسل ملف <code>.bytes</code> الآن.",
            reply_markup=home_button(),parse_mode="HTML")
        return

    if data=="main:skins":
        cd=cooldown_text(user.id,"skins")
        if cd:
            await q.edit_message_text(cd,reply_markup=home_button(),parse_mode="HTML"); return
        context.user_data["upload_mode"]="skins"
        context.user_data["await_skins"]=True
        await q.edit_message_text(
            feature_description("skins") + "\n\n"
            "📦 <b>الملفات المطلوبة:</b>\n"
            "• <code>ProjectData_slot_رقم.bytes</code>\n"
            "• <code>ProjectData_slot_رقم.meta</code>\n"
            "• <code>UserLevelData_رقم.bytes</code>\n\n"
            "⚠️ يجب أن تكون ملفات الـSlot الثلاثة موجودة معًا داخل ZIP.",
            reply_markup=home_button(),parse_mode="HTML")
        return

    if data=="main:help":
        await q.edit_message_text("📖 <b>طريقة الاستخدام</b>\n\nاختر القسم الذي تريد معرفة طريقة استخدامه:", reply_markup=help_menu(), parse_mode="HTML")
        return
    if data.startswith("guide:"):
        key=data.split(":",1)[1]
        if key not in ("map_info","stars","uid","block","settings","skins"):
            return
        text = guide_text(key)
        actions = {
            "map_info": emoji_button("️ فتح معلومات الخريطة", "main:map_info", "map_info"),
            "stars": emoji_button(" فتح إضافة نجوم", "main:stars", "stars"),
            "uid": emoji_button(" فتح إزالة UID", "main:uid", "uid"),
            "block": emoji_button(" فتح الكتلة", "main:block", "block"),
            "settings": emoji_button("️ فتح تعديل إعدادات الخريطة", "main:settings", "settings"),
            "skins": emoji_button(" فتح السكنات", "main:skins", "skins"),
        }
        await q.edit_message_text(
            text,
            reply_markup=InlineKeyboardMarkup([
                [actions[key]],
                [emoji_button(" طريقة الاستخدام", "main:help", "help")]
            ]),
            parse_mode="HTML"
        )
        return
    if data in ("help:block","help:settings","help:skins"):
        key=data.split(":",1)[1]
        vid=SAVED_HELP_VIDEOS.get(key,{}).get("file_id")
        labels={"block":"شرح كتلة","settings":"تعديل إعدادات الخريطة","skins":"سكنات"}
        if not vid:
            await q.edit_message_text(f"لم تتم إضافة {labels[key]} حتى الآن.", reply_markup=help_menu())
            return
        try:
            await context.bot.send_video(chat_id=chat, video=vid, caption=labels[key], reply_markup=help_menu())
        except Exception:
            await q.edit_message_text("تعذر إرسال فيديو الشرح.", reply_markup=help_menu())
        return

    if data=="main:support":
        await q.edit_message_text(
            "مرحبا في دعم بوت عبودي التوب 👋\n\nاختر تقرير الذي تريد إرسال:",
            reply_markup=support_menu())
        return

    # Support flow
    if data in ("support:report","support:improve"):
        kind="إبلاغ" if data=="support:report" else "تحسينات"
        context.user_data["report_kind"]=kind
        context.user_data["report_wait_text"]=True
        await q.edit_message_text(
            f"لقد اخترت {kind}.\nاكتب البلاغ (ما الذي حدث لك؟)" if kind=="إبلاغ"
            else "لقد اخترت إرسال تحسينات.\nاكتب التحسين أو الاقتراح:",
            reply_markup=InlineKeyboardMarkup([[emoji_button(" إلغاء","support:cancel","cancel")]]))
        return

    if data=="support:photo":
        if not context.user_data.get("report_text"):
            await q.edit_message_text("❌ لا يوجد تقرير قيد الإرسال.",reply_markup=support_menu()); return
        context.user_data["await_report_photo"]=True
        await q.edit_message_text("🖼️ أرسل الصورة الآن مع رسالة اختيارية، أو أرسل الصورة فقط.")
        return

    if data=="support:no_photo":
        await finalize_report(update, context, with_photo=False)
        return

    if data=="support:cancel":
        for k in ("report_kind","report_wait_text","report_text","await_report_photo"):
            context.user_data.pop(k,None)
        await q.edit_message_text("❌ تم إلغاء التقرير.",reply_markup=main_menu_kb())
        return

    if data.startswith("reply_report:") and chat==ADMIN_ID:
        rid=data.split(":",1)[1]
        report=REPORTS.get(rid)
        if not report:
            await q.answer("التقرير غير موجود",show_alert=True); return
        context.user_data["admin_reply_to"]=rid
        await q.edit_message_text(f"↩️ الرد على الشكوى رقم {rid}\n\nاكتب الرد الآن:")
        return

    # Existing settings callbacks
    if data=="back":
        if not s or not s.get("msg"):
            await q.edit_message_text("🏠 الرئيسية",reply_markup=main_menu_kb())
        else:
            s["pending"]=None
            await q.edit_message_text("📂 اختر القسم:",reply_markup=cats_kb())
        return

    if not s or not s.get("msg"):
        await q.edit_message_text("❌ أرسل ملف .bytes أولاً.",reply_markup=main_menu_kb()); return

    if data=="clear":
        SESSIONS.pop(chat,None)
        shutil.rmtree(s["dir"],ignore_errors=True)
        await q.edit_message_text("🗑 تم حذف ملف الإعدادات.",reply_markup=main_menu_kb()); return

    if data=="export":
        out=Path(s["dir"])/s["file"]
        out.write_bytes(s["msg"].SerializeToString())
        await q.message.reply_document(out.open("rb"),caption="✅ تم تصدير مشروع الإعدادات.")
        return

    if data.startswith("cat:"):
        ci=int(data.split(":")[1]); s["pending"]=None
        await q.edit_message_text("⚙️ "+list(CATEGORY_MAPPING)[ci]+"\n\nاختر الإعداد:",reply_markup=sets_kb(ci)); return

    if data.startswith("set:"):
        _,sid,ci=data.split(":"); sid=int(sid); ci=int(ci)
        m=next((x for x in METADATA if x["ID"]==sid),None)
        if not m:return
        st=settings(s["msg"]); x=find(st,sid)
        if x is None:x=st.add(); x.id=sid
        if m["Type"]=="boolean":
            x.enable=not x.enable
            kb=InlineKeyboardMarkup([
                [plain_button(" تغيير الحالة",callback_data=f"set:{sid}:{ci}")],
                [plain_button("️ الإعدادات",callback_data=f"cat:{ci}")],
                [emoji_button(" الرئيسية","main:home","back")]])
            await q.edit_message_text(f"🔧 {name(m['Name'])}\nالحالة: {val(x,m)}",reply_markup=kb)
        else:
            s["pending"]={"sid":sid,"ci":ci}
            await q.edit_message_text(f"✏️ {name(m['Name'])}\nالقيمة الحالية: {val(x,m)}\n\nأرسل القيمة الجديدة كرقم.")
        return

async def finalize_report(update: Update, context: ContextTypes.DEFAULT_TYPE, with_photo=False):
    user=update.effective_user
    kind=context.user_data.get("report_kind","إبلاغ")
    body=context.user_data.get("report_text","")
    rid=str(user.id)+"_"+str(update.message.message_id if update.message else update.callback_query.message.message_id)
    username=f"@{user.username}" if user.username else "لا يوجد"
    report={"user_id":user.id,"chat_id":update.effective_chat.id,"kind":kind,"text":body,"photo":None}
    REPORTS[rid]=report
    REPORTS[rid]["status"]="جديدة"
    save_reports()
    caption=(
        "📣 تقرير جديد من بوت عبودي التوب\n\n"
        f"👤 اسم المستخدم: {user.full_name}\n"
        f"🔹 المعرف (يوزر): {username}\n"
        f"🆔 الآي دي: {user.id}\n"
        "📦 النوع: شكوى\n"
        f"🎯 نوع الشكوى ({kind}):\n"
        f"📝 النص:\n{body}"
    )
    kb=InlineKeyboardMarkup([[plain_button("↩️ رد على شكوى",callback_data=f"reply_report:{rid}")]])
    photo_id=context.user_data.get("report_photo")
    try:
        if with_photo and photo_id:
            await context.bot.send_photo(chat_id=ADMIN_ID,photo=photo_id,caption=caption,reply_markup=kb)
        else:
            await context.bot.send_message(chat_id=ADMIN_ID,text=caption,reply_markup=kb)
    except Exception as e:
        logging.exception("report send failed")
        await update.effective_message.reply_text("❌ تعذر إرسال الطلب للمشرف. تأكد أن البوت والمشرف في محادثة تسمح للبوت بالإرسال.")
        return
    for k in ("report_kind","report_wait_text","report_text","await_report_photo","report_photo"):
        context.user_data.pop(k,None)
    await update.effective_message.reply_text("✅ تم ارسال طلبك، يرجى الانتظار.",reply_markup=main_menu_kb())

async def video_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user=update.effective_user
    register_user(user)
    if not is_admin(user.id):
        return
    action=context.user_data.get("admin_action","")
    if action.startswith("help_video:"):
        key=action.split(":",1)[1]
        SAVED_HELP_VIDEOS[key]={"file_id":update.message.video.file_id,"updated_by":user.id}
        save_help_videos()
        context.user_data.pop("admin_action",None)
        await update.message.reply_text("تم حفظ شرح طريقة الاستخدام.", reply_markup=admin_help_videos_kb())
        return
    if action=="help_video":
        SAVED_HELP_VIDEOS["settings"]={"file_id":update.message.video.file_id,"updated_by":user.id}
        save_help_videos()
        context.user_data.pop("admin_action",None)
        await update.message.reply_text("تم حفظ الفيديو.", reply_markup=admin_help_videos_kb())
        return

async def document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    if is_blocked(user.id) and not is_admin(user.id):
        await update.message.reply_text(" تم حظرك من استخدام البوت.")
        return
    d=update.message.document
    if is_admin(user.id) and context.user_data.get("admin_action")=="block_upload":
        if not d:
            return
        SAVED_BLOCK={"file_id":d.file_id,"file_name":d.file_name or "block_file"}
        globals()["SAVED_BLOCK"]=SAVED_BLOCK
        save_block()
        context.user_data.pop("admin_action",None)
        await update.message.reply_text("تم رفع ملف الكتلة وتفعيل الزر.", reply_markup=admin_kb())
        return
    # A report may optionally use an image/document as evidence.
    if context.user_data.get("await_report_photo"):
        context.user_data["report_photo"]=d.file_id if d else None
        await finalize_report(update, context, with_photo=False)
        return
    if not d:return
    chat=update.effective_chat.id

    if context.user_data.get("upload_mode") == "remove_uid":
        context.user_data.pop("upload_mode", None)
        if not d.file_name.lower().endswith(".bytes"):
            await update.message.reply_text("❌ يجب أن يكون الملف بامتداد .bytes", reply_markup=main_menu_kb())
            return
        f = await context.bot.get_file(d.file_id)
        bio = BytesIO(); await f.download_to_memory(out=bio)
        modified, ok = remove_uid_pattern(bio.getvalue())
        if not ok:
            await update.message.reply_text("❌ النمط المطلوب غير موجود. لم يتم تعديل الملف.", reply_markup=main_menu_kb())
            return
        out = BytesIO(modified); out.name = f"modified_{d.file_name}"; out.seek(0)
        await update.message.reply_document(out, filename=out.name, caption="✅ تم حذف UID بنجاح")
        set_feature_cooldown(user.id,"uid")
        return

    # The user must choose a section before sending a file.
    upload_mode = context.user_data.get("upload_mode")
    if not upload_mode:
        # Intentionally stay silent until a section is selected.
        return

    # Skins mode
    if upload_mode == "skins" and context.user_data.get("await_skins"):
        context.user_data["await_skins"]=False
        if not d.file_name.lower().endswith(".zip"):
            await update.message.reply_text("❌ قسم السكنات يحتاج ملف ZIP فقط.",reply_markup=main_menu_kb())
            return
        work=Path(tempfile.mkdtemp(prefix="skins_"))
        src=work/d.file_name
        f=await context.bot.get_file(d.file_id)
        await f.download_to_drive(src)
        out=work/("patched_"+d.file_name)
        try:
            logs=patch_skins_zip(src,out)
            caption="👕 تم تجهيز السكنات بنجاح.\n\n" + "\n".join(logs[-5:])
            await update.message.reply_document(out.open("rb"),caption=caption)
            set_feature_cooldown(user.id,"skins")
        except Exception as e:
            logging.exception("skin patch failed")
            msg = str(e)
            if msg.startswith("ملف ناقص:"):
                await update.message.reply_text("❌ <b>ملف ناقص</b>:\n" + msg.split("\n",1)[1], reply_markup=main_menu_kb(), parse_mode="HTML")
            else:
                await update.message.reply_text(f"❌ فشل تجهيز السكنات:\n{msg}",reply_markup=main_menu_kb())
        finally:
            shutil.rmtree(work,ignore_errors=True)
        return

    # Settings project .bytes
    if upload_mode != "settings":
        return
    if not d.file_name.lower().endswith(".bytes"):
        await update.message.reply_text("❌ أرسل ملف .bytes لقسم إعدادات البوت الأول، أو اختر «سكنات» من القائمة.")
        return
    await update.message.chat.send_action(ChatAction.TYPING)
    work=Path(tempfile.mkdtemp(prefix="ugc_"))
    path=work/d.file_name
    f=await context.bot.get_file(d.file_id)
    await f.download_to_drive(path)
    try:
        msg=UGC(); msg.ParseFromString(path.read_bytes())
    except Exception:
        shutil.rmtree(work,ignore_errors=True)
        await update.message.reply_text("❌ الملف غير صالح أو غير مدعوم.",reply_markup=main_menu_kb()); return
    SESSIONS[chat]={"msg":msg,"file":d.file_name,"dir":str(work),"pending":None}
    set_feature_cooldown(user.id,"settings")
    context.user_data.pop("upload_mode", None)
    await update.message.reply_text(
        "✅ تم تحميل ملف إعدادات البوت الأول.\n\n📂 اختر قسم الإعدادات الذي تريد تعديله:",
        reply_markup=cats_kb()
    )

async def stars_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """فتح قسم النجوم عند كتابة ستار/نجوم، لجميع المستخدمين المسموح لهم."""
    user = update.effective_user
    register_user(user)
    if is_blocked(user.id) and not is_admin(user.id):
        await update.message.reply_text(" تم حظرك من استخدام البوت.")
        return
    t, k = stars_menu(user)
    await update.message.reply_text(t, reply_markup=k, parse_mode="HTML")

async def text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    admin_action = context.user_data.get("admin_action")

    if is_admin(user.id) and admin_action == "add_points_id":
        raw_id = (update.message.text or "").strip()
        if not raw_id.isdigit():
            await update.message.reply_text("❌ أرسل ID صحيحًا، أرقام فقط.")
            return

        target_id = int(raw_id)
        data = stars_core.load_data()
        target = data.get("users", {}).get(str(target_id))
        if target is None:
            await update.message.reply_text(
                f"❌ لم يتم العثور على المستخدم: <code>{target_id}</code>",
                parse_mode="HTML"
            )
            context.user_data.pop("admin_action", None)
            return

        context.user_data["points_target_id"] = target_id
        context.user_data["admin_action"] = "add_points_amount"
        await update.message.reply_text(
            "👤 <b>تم العثور على المستخدم</b>\n\n"
            f"🆔 ID: <code>{target_id}</code>\n"
            f"💳 الرصيد الحالي: <b>{int(target.get('points', 0) or 0)}</b> نقطة\n\n"
            " أرسل الآن <b>عدد النقاط</b> التي تريد إضافتها:",
            parse_mode="HTML"
        )
        return

    if is_admin(user.id) and admin_action == "add_points_amount":
        raw_amount = (update.message.text or "").strip()
        if not raw_amount.isdigit() or int(raw_amount) <= 0:
            await update.message.reply_text("❌ أرسل عدد نقاط صحيح أكبر من صفر.")
            return

        amount = int(raw_amount)
        target_id = int(context.user_data.get("points_target_id", 0))
        data = stars_core.load_data()
        target = data.get("users", {}).get(str(target_id))
        if target is None:
            await update.message.reply_text("❌ المستخدم غير موجود.")
            context.user_data.pop("admin_action", None)
            context.user_data.pop("points_target_id", None)
            return

        old_balance = int(target.get("points", 0) or 0)
        new_balance = old_balance + amount
        target["points"] = new_balance
        stars_core.save_data(data)

        context.user_data.pop("admin_action", None)
        context.user_data.pop("points_target_id", None)

        await update.message.reply_text(
            "✅ <b>تمت إضافة النقاط بنجاح</b>\n\n"
            f"👤 المستخدم: <code>{target_id}</code>\n"
            f" المضاف: <b>+{amount}</b> نقطة\n"
            f"💳 الرصيد الجديد: <b>{new_balance}</b> نقطة",
            parse_mode="HTML"
        )

        # Notify ONLY after the points have actually been saved.
        try:
            await context.bot.send_message(
                chat_id=target_id,
                text=(
                    "🎉 <b>تم حصولك على نقاط!</b>\n\n"
                    f" تمت إضافة: <b>+{amount} نقطة</b>\n"
                    f"💳 رصيدك الحالي: <b>{new_balance} نقطة</b>\n\n"
                    "✅ تمت العملية بنجاح."
                ),
                parse_mode="HTML"
            )
        except Exception:
            logging.exception("points success notification failed")
        return

    if is_blocked(user.id) and not is_admin(user.id):
        await update.message.reply_text(" تم حظرك من استخدام البوت.")
        return

    # فتح قسم إضافة نجوم عند كتابة الكلمة مباشرة
    raw_text = re.sub(r"\s+", " ", (update.message.text or "").strip().casefold())
    if raw_text in {"ستار", "ستارز", "star", "stars", "نجوم", "إضافة نجوم", "اضافة نجوم", " ستار", " نجوم"}:
        t, k = stars_menu(user)
        await update.message.reply_text(t, reply_markup=k, parse_mode="HTML")
        return

    if context.user_data.get("await_referral_captcha"):
        raw = (update.message.text or "").strip()
        if not verify_referral_captcha(user.id, raw):
            await update.message.reply_text("❌ إجابة غير صحيحة. حاول مرة ثانية بنفس المسألة.")
            return
        context.user_data.pop("await_referral_captcha", None)
        try:
            bonus_data = stars_core.load_data()
            bonus_user = stars_core.get_user(bonus_data, user.id)
            if not bonus_user.get("welcome_bonus_claimed", False):
                bonus_user["points"] = int(bonus_user.get("points", 0)) + 150
                bonus_user["welcome_bonus_claimed"] = True
                stars_core.save_data(bonus_data)
        except Exception:
            logging.exception("verified welcome bonus failed")
        await update.message.reply_text(
            "✅ تم التحقق بنجاح!\n\n"
            "🎁 تم تفعيل حسابك بنجاح. ابدأ باستخدام البوت الآن.",
            reply_markup=main_menu_kb())
        return

    if MAP_STATES.get(update.effective_chat.id) == "waiting_for_map_code":
        MAP_STATES.pop(update.effective_chat.id, None)
        map_code = (update.message.text or "").strip().split()[0] if (update.message.text or "").strip() else ""
        map_code = map_code.lstrip("#")
        wait = await update.message.reply_text("⏳ جاري البحث عن الخريطة...")
        info, error = get_map_info(map_code)
        if error:
            await wait.edit_text(error)
            return
        set_feature_cooldown(user.id,"map_info")
        await qualify_referral_and_notify(context, user.id)
        formatted = format_map_info(info)
        try:
            if info.get("image"):
                r = rq.get(info["image"], timeout=10, verify=False)
                if r.status_code == 200:
                    await wait.delete()
                    await update.message.reply_photo(photo=r.content, caption=formatted, parse_mode="HTML")
                    return
        except Exception:
            pass
        await wait.edit_text(formatted, parse_mode="HTML")
        return

    # Long subscription user input
    long_step=context.user_data.get("long_sub_step")
    if long_step:
        raw=(update.message.text or "").strip()
        if long_step=="amount":
            if not raw.isdigit() or int(raw)<=0:
                await update.message.reply_text("❌ أرسل رقم صحيح."); return
            amount=int(raw); _,u=sync_points_user(user)
            if amount>int(u.get("points",0)):
                await update.message.reply_text(f"❌ نقاطك غير كافية. رصيدك: {u.get('points',0)}"); return
            context.user_data["long_sub_amount"]=amount; context.user_data["long_sub_step"]="region"
            keys=list(REGION_URLS_LOCAL.keys()) or ["ME"]; rows=[]
            for i in range(0,len(keys),3):
                rows.append([plain_button(f"{REGION_FLAGS_LOCAL.get(k,'')} {k}",callback_data=f"longsub:region:{k}") for k in keys[i:i+3]])
            await update.message.reply_text(f" {amount} نقطة\n\n اختر المنطقة:",reply_markup=InlineKeyboardMarkup(rows)); return
        if long_step=="map":
            code=validate_long_sub_code(raw)
            if not code:
                await update.message.reply_text("❌ رمز طويل غير صالح.\nيجب أن يكون بالشكل: <code>#FREEFIRE</code> + 36 حرف/رقم (المجموع 45 حرفاً).",parse_mode="HTML",reply_markup=home_button()); return
            amount=int(context.user_data.get("long_sub_amount",0)); region=context.user_data.get("long_sub_region","ME")
            context.user_data.pop("long_sub_step",None); context.user_data.pop("long_sub_amount",None); context.user_data.pop("long_sub_region",None)
            wait=await update.message.reply_text("⏳ جاري البحث عن الخريطة قبل بدء العملية...",parse_mode="HTML")
            info,error=get_map_info(code.lstrip("#"))
            if error or not info:
                await wait.edit_text("❌ رمز الخريطة غير صحيح أو الخريطة غير موجودة.\nلم تبدأ العملية ولم يتم خصم أي نقاط.",reply_markup=home_button(),parse_mode="HTML"); return
            await wait.edit_text(f"✅ تم العثور على الخريطة: <b>{html.escape(str(info.get('name','غير معروف')))}</b>\n⏳ جاري بدء عملية الاشتراكات بالرمز الطويل...",parse_mode="HTML")
            ok,status=await enqueue_long_sub_job(context,update.effective_chat.id,region,code,amount)
            await update.message.reply_text(status,parse_mode="HTML",reply_markup=home_button()); return

    # Stars user input
    stars_step=context.user_data.get("stars_step")
    if stars_step:
        raw=(update.message.text or "").strip()
        if stars_step=="amount":
            if not raw.isdigit() or int(raw)<=0: await update.message.reply_text("❌ أرسل رقم صحيح."); return
            amount=int(raw); _,u=sync_points_user(user)
            if amount>int(u.get("points",0)): await update.message.reply_text(f"❌ نقاطك غير كافية. رصيدك: {u.get('points',0)}"); return
            context.user_data["stars_amount"]=amount; context.user_data["stars_step"]="region"; keys=list(REGION_URLS_LOCAL.keys()) or ["ME"]; rows=[]
            for i in range(0,len(keys),3): rows.append([plain_button(f"{REGION_FLAGS_LOCAL.get(k,'')} {k}",callback_data=f"stars:region:{k}") for k in keys[i:i+3]])
            await update.message.reply_text(f" {amount} نقطة\n\n اختر المنطقة:",reply_markup=InlineKeyboardMarkup(rows)); return
        if stars_step=="map":
            code=stars_core.clean_code(raw); amount=int(context.user_data.get("stars_amount",0)); action=context.user_data.get("stars_action","like"); region=context.user_data.get("stars_region","ME")
            if action == "subscribe":
                if not re.fullmatch(r"#[A-Za-z0-9]{6}", raw.strip()):
                    await update.message.reply_text("❌ رمز الاشتراك القصير غير صالح.\nاستخدم رمزاً بالشكل <code>#G09P75</code> (7 أحرف مع #).",parse_mode="HTML",reply_markup=home_button()); return
                wait=await update.message.reply_text("🔎 جاري البحث عن الخريطة...",parse_mode="HTML")
                info,error=get_map_info(code.lstrip("#"))
                if error or not info:
                    await wait.edit_text("❌ رمز الخريطة غير صحيح أو الخريطة غير موجودة.\nلم تبدأ العملية ولم يتم خصم أي نقاط.",parse_mode="HTML",reply_markup=home_button()); return
                await wait.edit_text(f"✅ تم العثور على الخريطة: <b>{html.escape(str(info.get('name','غير معروف')))}</b>\n⏳ جاري بدء عملية الاشتراكات...",parse_mode="HTML")
            elif len(code)<3:
                await update.message.reply_text("❌ كود الخريطة غير صالح.",reply_markup=home_button()); return
            for k in ("stars_step","stars_amount","stars_action","stars_region"): context.user_data.pop(k,None)
            ok, status = await enqueue_star_job(context, update.effective_chat.id, action, region, code, amount)
            await update.message.reply_text(status, parse_mode="HTML", reply_markup=home_button())
            return

    # Redeem stars code
    if context.user_data.get("redeem_stars"):
        code=stars_core.clean_code(update.message.text or ""); data2=stars_core.load_data(); u2=stars_core.get_user(data2,user.id); info=data2.get("codes",{}).get(code)
        if not info: await update.message.reply_text("❌ الكود غير صالح."); return
        if code in u2.get("redeemed",[]): await update.message.reply_text("❌ استخدمت هذا الكود مسبقاً."); return
        if isinstance(info,(int,float)): pts=int(info); used=0; maxr=10; unlimited=False
        else: pts=int(info.get("points",0)); used=int(info.get("used",0)); maxr=int(info.get("max_redeem",10)); unlimited=bool(info.get("unlimited",False))
        if not unlimited and used>=maxr: await update.message.reply_text("❌ انتهت صلاحية الكود."); return
        u2["points"]=u2.get("points",0)+pts
        u2.setdefault("redeemed",[]).append(code)
        if not isinstance(info, dict):
            info={"points":pts,"used":used,"max_redeem":maxr,"unlimited":unlimited}
        info["points"]=pts
        info["used"]=used+1
        info["max_redeem"]=maxr
        info["unlimited"]=unlimited
        info.setdefault("redemptions",[]).append({
            "user_id": int(user.id),
            "username": user.username or "",
            "name": user.full_name or "",
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "points": pts
        })
        if not unlimited and info["used"]>=maxr: data2["codes"].pop(code,None)
        else: data2["codes"][code]=info
        stars_core.save_data(data2); context.user_data.pop("redeem_stars",None); await update.message.reply_text(f"✅ تم إضافة <b>{pts}</b> نقطة.\n💰 رصيدك: <b>{u2['points']}</b>",parse_mode="HTML",reply_markup=home_button()); return

    admin_action = context.user_data.get("admin_action")
    if admin_action=="star_points" and is_admin(user.id):
        raw=(update.message.text or "").strip()
        if not raw.isdigit() or int(raw)<=0:
            await update.message.reply_text("❌ أرسل عدد نقاط صحيح.")
            return
        context.user_data["star_code_points"]=int(raw)
        context.user_data["admin_action"]="star_max"
        await update.message.reply_text("👥 أرسل عدد الأشخاص المسموح لهم باستخدام الكود:")
        return
    if admin_action=="star_max" and is_admin(user.id):
        raw=(update.message.text or "").strip()
        if not raw.isdigit() or int(raw)<=0:
            await update.message.reply_text("❌ أرسل عدد صحيح أكبر من صفر.")
            return
        max_redeem=int(raw)
        points=int(context.user_data.pop("star_code_points",0))
        code=context.user_data.pop("generated_code",make_star_code())
        data2=stars_core.load_data()
        data2.setdefault("codes",{})[code]={
            "points":points,"used":0,"max_redeem":max_redeem,
            "unlimited":False,"redemptions":[]
        }
        stars_core.save_data(data2)
        context.user_data.pop("admin_action",None)
        await update.message.reply_text(
            f" <b>تم إنشاء الكود</b>\n\n <code>{code}</code>\n النقاط: <b>{points}</b>\n عدد الاستخدامات: <b>{max_redeem}</b>",
            parse_mode="HTML",reply_markup=admin_kb())
        return
    if admin_action=="star_delete" and is_admin(user.id):
        code=stars_core.clean_code(update.message.text or ""); data2=stars_core.load_data(); ok=code in data2.get("codes",{}); data2.get("codes",{}).pop(code,None); stars_core.save_data(data2); context.user_data.pop("admin_action",None); await update.message.reply_text("✅ تم حذف الكود." if ok else "❌ الكود غير موجود.",reply_markup=admin_kb()); return

    # Owner admin text actions
    admin_action = context.user_data.get("admin_action")
    if admin_action == "welcome_text" and is_admin(user.id):
        global WELCOME_TEXT
        value=(update.message.text or "").strip()
        if not value:
            await update.message.reply_text("❌ أرسل نص الترحيب.")
            return
        WELCOME_TEXT=value
        save_welcome()
        context.user_data.pop("admin_action",None)
        await update.message.reply_text("✅ تم تغيير رسالة الترحيب وحفظها.", reply_markup=admin_kb())
        return

    # Custom emoji ID
    if admin_action and is_admin(user.id) and admin_action.startswith("emoji:"):
        key=admin_action.split(":",1)[1]
        value=(update.message.text or "").strip()
        if not value.isdigit():
            await update.message.reply_text("❌ أرسل Custom Emoji ID رقمي فقط.")
            return
        CUSTOM_EMOJIS[key]=value
        save_emojis()
        context.user_data.pop("admin_action",None)
        await update.message.reply_text(f"✅ تم تغيير إيموجي {EMOJI_NAMES.get(key,key)} إلى:\n<code>{value}</code>", reply_markup=admin_emoji_kb(), parse_mode="HTML")
        return

    if admin_action and is_admin(user.id):
        raw_id = update.message.text.strip()
        if not raw_id.isdigit():
            await update.message.reply_text("❌ أرسل ID رقمي فقط.")
            return
        uid = str(int(raw_id))
        if uid == str(ADMIN_ID):
            await update.message.reply_text("❌ لا يمكن حظر المالك.")
            context.user_data.pop("admin_action", None)
            return
        if uid not in USERS:
            USERS[uid] = {"id": int(uid), "name": "", "username": "", "blocked": False, "messages": 0}
        if admin_action == "ban":
            USERS[uid]["blocked"] = True
            msg = f"🚫 تم حظر المستخدم <code>{uid}</code>."
        else:
            USERS[uid]["blocked"] = False
            msg = f"🔓 تم فتح المستخدم <code>{uid}</code>."
        save_users()
        context.user_data.pop("admin_action", None)
        await update.message.reply_text(msg, reply_markup=admin_kb(), parse_mode="HTML")
        return

    # Admin reply to a report
    rid=context.user_data.get("admin_reply_to")
    if rid and update.effective_user.id==ADMIN_ID:
        report=REPORTS.get(rid)
        if not report:
            context.user_data.pop("admin_reply_to",None)
            await update.message.reply_text("❌ التقرير غير موجود.")
            return
        try:
            await context.bot.send_message(
                chat_id=report["chat_id"],
                text=f"📩 رد من دعم بوت عبودي التوب:\n\n{update.message.text}"
            )
            REPORTS.pop(rid, None)
            save_reports()
            await update.message.reply_text("تم إرسال الرد وحذف الشكوى من رسائل المشاكل.", reply_markup=admin_kb())
        except Exception:
            await update.message.reply_text("❌ تعذر إرسال الرد، ولم يتم حذف الشكوى.")
        context.user_data.pop("admin_reply_to",None)
        return

    # User report text
    if context.user_data.get("report_wait_text"):
        context.user_data["report_text"]=update.message.text.strip()
        context.user_data["report_wait_text"]=False
        await update.message.reply_text(
            "هل تريد رفع التقرير مع صورة؟",
            reply_markup=report_attach_menu())
        return

    s=SESSIONS.get(update.effective_chat.id)
    if not s or not s.get("pending"): return
    p=s["pending"]; m=next((x for x in METADATA if x["ID"]==p["sid"]),None)
    raw=update.message.text.strip().replace(",",".")
    try:
        v=float(raw) if m["Type"]=="float" else int(raw)
    except:
        await update.message.reply_text("❌ قيمة غير صحيحة، أرسل رقماً فقط."); return
    st=settings(s["msg"]); x=find(st,p["sid"])
    if x is None:x=st.add(); x.id=p["sid"]
    if m["Type"]=="float":x.ratio=v
    else:x.value=v
    s["pending"]=None
    await update.message.reply_text(f"✅ تم حفظ {name(m['Name'])} = {v}",reply_markup=sets_kb(p["ci"]))

async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    register_user(user)
    if is_blocked(user.id) and not is_admin(user.id):
        await update.message.reply_text(" تم حظرك من استخدام البوت.")
        return
    if context.user_data.get("await_report_photo"):
        context.user_data["report_photo"]=update.message.photo[-1].file_id
        await finalize_report(update, context, with_photo=True)

async def post_init(application):
    return None

async def global_error_handler(update, context):
    logging.exception("Unhandled update error", exc_info=context.error)
    try:
        msg = getattr(update, "effective_message", None)
        if msg:
            await msg.reply_text("❌ حدث خطأ في هذه العملية فقط. البوت مستمر بالعمل.")
    except Exception:
        pass

