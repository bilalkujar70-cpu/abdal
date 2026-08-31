# باقات النقاط المدفوعة بـ Telegram Stars
STAR_POINT_PACKAGES = {
    100: 1,
    200: 2,
    300: 3,
    400: 4,
    500: 5,
    600: 6,
    700: 7,
    800: 8,
    900: 9,
    1000: 10,
}

def stars_buy_menu():
    rows=[]
    packages=list(STAR_POINT_PACKAGES.items())
    for i in range(0, len(packages), 2):
        row=[]
        for points, stars in packages[i:i+2]:
            row.append(
                emoji_button(f"{points} نقطة — {stars} ", f"stars:buy:{points}", "stars")
            )
        rows.append(row)
    rows.append([emoji_button(" رجوع", "main:stars", "back")])
    return InlineKeyboardMarkup(rows)

async def send_points_invoice(ctx, chat_id, user_id, points, stars):
    payload=f"points:{user_id}:{points}:{stars}"
    await ctx.bot.send_invoice(
        chat_id=chat_id,
        title=f"شراء {points} نقطة",
        description=f"إضافة {points} نقطة إلى رصيدك مقابل {stars} نجمة Telegram.",
        payload=payload,
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label=f"{points} نقطة", amount=stars)]
    )

async def precheckout_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query=update.pre_checkout_query
    try:
        parts=query.invoice_payload.split(":")
        if len(parts) != 4 or parts[0] != "points":
            await query.answer(ok=False, error_message="❌ بيانات الدفع غير صالحة.")
            return

        payload_user=int(parts[1])
        points=int(parts[2])
        stars=int(parts[3])

        if payload_user != query.from_user.id:
            await query.answer(ok=False, error_message="❌ هذه الفاتورة ليست لحسابك.")
            return

        if STAR_POINT_PACKAGES.get(points) != stars or query.currency != "XTR" or query.total_amount != stars:
            await query.answer(ok=False, error_message="❌ بيانات السعر غير صحيحة.")
            return

        await query.answer(ok=True)
    except Exception:
        logging.exception("pre-checkout validation failed")
        await query.answer(ok=False, error_message="❌ تعذر التحقق من عملية الدفع.")

async def successful_payment_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    payment=update.message.successful_payment
    user=update.effective_user
    if not payment:
        return

    try:
        parts=payment.invoice_payload.split(":")
        if len(parts) != 4 or parts[0] != "points":
            return

        payload_user=int(parts[1])
        points=int(parts[2])
        stars=int(parts[3])

        if payload_user != user.id:
            return
        if STAR_POINT_PACKAGES.get(points) != stars:
            return
        if payment.currency != "XTR" or payment.total_amount != stars:
            return

        data=stars_core.load_data()
        u=stars_core.get_user(data, user.id)

        # منع إضافة النقاط مرتين لنفس عملية الدفع
        charge_id=getattr(payment, "telegram_payment_charge_id", "") or ""
        paid_ids=data.setdefault("star_payments", {})
        if charge_id and charge_id in paid_ids:
            await update.message.reply_text("ℹ️ تم تسجيل عملية الدفع هذه مسبقاً.", reply_markup=home_button())
            return

        u["points"]=int(u.get("points",0)) + points
        u.setdefault("star_purchases", []).append({
            "points": points,
            "stars": stars,
            "charge_id": charge_id,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")
        })
        if charge_id:
            paid_ids[charge_id]={
                "user_id": user.id,
                "points": points,
                "stars": stars,
                "time": time.time()
            }
        stars_core.save_data(data)

        await update.message.reply_text(
            f"✅ <b>تم الدفع بنجاح!</b>\n\n"
            f" المدفوع: <b>{stars}</b> نجوم\n"
            f"💰 تمت إضافة: <b>{points}</b> نقطة\n"
            f"📊 رصيدك الآن: <b>{u['points']}</b> نقطة",
            reply_markup=home_button(),
            parse_mode="HTML"
        )
    except Exception:
        logging.exception("successful payment handling failed")
        await update.message.reply_text(
            "⚠️ تم استلام الدفع، لكن حدث خطأ أثناء إضافة النقاط. يرجى التواصل مع الدعم.",
            reply_markup=home_button()
        )

def codes_text():
    data=stars_core.load_data(); codes=data.get("codes",{})
    if not codes:return "🔑 <b>أكواد النجوم</b>\n\nلا توجد أكواد حالياً."
    out=["🔑 <b>أكواد النجوم</b>"]
    for c,info in list(codes.items())[-30:][::-1]:
        if isinstance(info,(int,float)): out.append(f"<code>{c}</code> —  {int(info)}")
        else: out.append(f"<code>{c}</code> —  {info.get('points',0)} — {info.get('used',0)}/{info.get('max_redeem',10)}")
    return "\n".join(out)

def make_star_code(): return "STAR-"+"".join(random.choice(string.ascii_uppercase+string.digits) for _ in range(10))


USAGE_GROUP_ID = -1004493541592

async def notify_usage_group(ctx, user, section, details=""):
    try:
        name = getattr(user, "full_name", None) or getattr(user, "first_name", None) or "بدون اسم"
        username = getattr(user, "username", None)
        uid = getattr(user, "id", "")
        text = (
            "📌 استخدام جديد للبوت\n\n"
            f"👤 الاسم: {name}\n"
            f"🆔 ID: {uid}\n"
            f"🔗 اليوزر: @{username}" if username else f"🔗 اليوزر: بدون يوزر"
        )
        text += f"\n📂 القسم: {section}"
        if details:
            text += f"\n📝 التفاصيل: {details}"
        await ctx.bot.send_message(
            chat_id=USAGE_GROUP_ID,
            text=text,
            disable_web_page_preview=True
        )
        logging.info("Usage notification sent to %s for user %s", USAGE_GROUP_ID, uid)
    except Exception as exc:
        # Do not hide Telegram's actual error.
        logging.exception("Usage group send failed: %s", exc)

async def test_usage_group(ctx, user_id):
    try:
        await ctx.bot.send_message(
            chat_id=USAGE_GROUP_ID,
            text="🔔 اختبار اتصال سجل الاستخدام\n\nالبوت متصل بهذه المجموعة بنجاح."
        )
        return True, ""
    except Exception as exc:
        logging.exception("Usage group test failed: %s", exc)
        return False, f"{type(exc).__name__}: {exc}"



async def run_star_job(ctx, chat_id, action, region, map_code, amount):
    deducted = 0
    progress_message = None
    try:
        data = stars_core.load_data()
        u = stars_core.get_user(data, chat_id)
        points = int(u.get("points", 0))
        amount = int(amount)
        if amount <= 0:
            await ctx.bot.send_message(chat_id, "❌ العدد غير صحيح.", reply_markup=home_button()); return
        if points < amount:
            await ctx.bot.send_message(chat_id, f"❌ نقاطك غير كافية.\n💰 رصيدك: <b>{points}</b>", reply_markup=home_button(), parse_mode="HTML"); return
        u["points"] = points - amount
        stars_core.save_data(data); deducted = amount
        raw = stars_core.load_raw_accounts_file() or []
        accounts=[]
        for rec in raw:
            if isinstance(rec,dict):
                uid=rec.get("uid"); password=rec.get("password") or rec.get("pass")
                if uid is not None and password:
                    accounts.append({"record":rec,"u":str(uid),"p":str(password)})
        take=accounts[:amount]
        if not take:
            data=stars_core.load_data(); u=stars_core.get_user(data,chat_id); u["points"]=int(u.get("points",0))+deducted; stars_core.save_data(data); deducted=0
            await ctx.bot.send_message(chat_id," لا توجد حسابات متوفرة في acc.json.\n تمت إعادة نقاطك.",reply_markup=home_button()); return

        progress_message=await ctx.bot.send_message(chat_id, f"📊 <b>حالة العملية</b>\n\n🗺️ الخريطة: <code>{map_code}</code>\n📈 التقدم: <b>0</b> / <b>{len(take)}</b>\n📥 الاشتراكات: <b>0</b>\n❌ فشل: <b>0</b>", parse_mode="HTML")

        def run_one(item):
            try:
                result=stars_core.execute_with_retry({"u":item["u"],"p":item["p"]},region,action,map_code)
                return (bool(result[0]), str(result[1] or "")) if isinstance(result,tuple) else (bool(result),"")
            except Exception as exc:
                logging.exception("account execution failed uid=%s",item["u"]); return False,str(exc)

        good=[]; bad=[]; done=0
        loop=asyncio.get_running_loop()
        # تنفيذ الحسابات واحداً تلو الآخر حتى تبقى العملية واضحة،
        # وعند اكتمال كل الحسابات تتوقف العملية وتعرض النتيجة النهائية.
        for item in take:
            try:
                ok,reason=await loop.run_in_executor(None, run_one, item)
            except Exception as exc:
                ok,reason=False,str(exc)
            (good if ok else bad).append(item); done+=1
            try:
                await progress_message.edit_text(
                    f"📊 <b>حالة العملية</b>\n\n🗺️ الخريطة: <code>{map_code}</code>\n📈 التقدم: <b>{done}</b> / <b>{len(take)}</b>\n📥 الاشتراكات: <b>{len(good)}</b>\n❌ فشل: <b>{len(bad)}</b>", parse_mode="HTML")
            except Exception:
                pass

        async def safe_short_cleanup():
            try:
                if good:
                    await asyncio.to_thread(stars_core.consume_successful_accounts, [x["u"] for x in good])
                if bad:
                    await asyncio.to_thread(stars_core.move_failed_accounts_to_da, [x["record"] for x in bad])
            except Exception:
                logging.exception("short-sub account cleanup failed; bot will continue running")
        asyncio.create_task(safe_short_cleanup())

        refund=len(bad)+max(0,amount-len(take))
        data=stars_core.load_data(); u=stars_core.get_user(data,chat_id); u["points"]=int(u.get("points",0))+refund; u["total_subs"]=int(u.get("total_subs",0))+len(good); stars_core.save_data(data); deducted=0
        if good: set_feature_cooldown(chat_id,"stars")
        final=(f"{'✅' if good else '❌'} <b>انتهت العملية</b>\n\n🗺️ الخريطة: <code>{map_code}</code>\n📥 اشتراكات: <b>{len(good)}</b>\n❌ فشل: <b>{len(bad)}</b>\n💰 مسترجع: <b>{refund}</b>\n💳 رصيدك: <b>{u.get('points',0)}</b>")
        try: await progress_message.edit_text(final,reply_markup=home_button(),parse_mode="HTML")
        except Exception: await ctx.bot.send_message(chat_id,final,reply_markup=home_button(),parse_mode="HTML")
        if good:
            async def safe_short_post_success():
                try:
                    await asyncio.wait_for(qualify_referral_and_notify(ctx, chat_id), timeout=8)
                except Exception:
                    logging.exception("short-sub referral notification failed")
                try:
                    await ctx.bot.send_message(
                        chat_id=chat_id,
                        text=(
                            "🎉 <b>تمت العملية بنجاح!</b>\n\n"
                            f"🗺️ الخريطة: <code>{map_code}</code>\n"
                            f"📥 تمت إضافة: <b>{len(good)}</b> اشتراك\n"
                            f"❌ الفشل: <b>{len(bad)}</b>\n"
                            f"💳 رصيدك الحالي: <b>{u.get('points',0)}</b> نقطة"
                        ),
                        parse_mode="HTML"
                    )
                except Exception:
                    logging.exception("operation success notification failed")
                try:
                    await asyncio.wait_for(
                        notify_usage_group(ctx, u, "إضافة نجوم",
                                           f"الخريطة: {map_code} | المطلوب: {amount} | نجح: {len(good)} | فشل: {len(bad)}"),
                        timeout=8
                    )
                except Exception:
                    logging.exception("short-sub usage notification failed")
            asyncio.create_task(safe_short_post_success())
    except asyncio.CancelledError:
        raise
    except Exception:
        logging.exception("STAR JOB UNHANDLED ERROR")
        if deducted:
            try:
                data=stars_core.load_data(); u=stars_core.get_user(data,chat_id); u["points"]=int(u.get("points",0))+deducted; stars_core.save_data(data)
            except Exception: logging.exception("stars refund failed")
        try: await ctx.bot.send_message(chat_id,"❌ حدث خطأ أثناء معالجة الطلب.\n💰 تمت إعادة النقاط المحجوزة، والبوت مستمر بالعمل.",reply_markup=home_button())
        except Exception: logging.exception("could not report star failure")


LONG_SUB_CODE_PATTERN = re.compile(r"^#FREEFIRE[A-Za-z0-9]{36}$")

