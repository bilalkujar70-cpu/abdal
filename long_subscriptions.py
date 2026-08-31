def validate_long_sub_code(raw):
    code=(raw or "").strip().split()[0] if (raw or "").strip() else ""
    if not LONG_SUB_CODE_PATTERN.fullmatch(code):
        return None
    return code

LONG_SUB_ACTIVE = set()
LONG_SUB_TASKS = set()

def _track_long_sub_task(task):
    LONG_SUB_TASKS.add(task)
    def _done(t):
        LONG_SUB_TASKS.discard(t)
        try:
            exc = t.exception()
            if exc:
                logging.exception("LONG SUB background task ended with error", exc_info=exc)
        except (asyncio.CancelledError, Exception):
            pass
    task.add_done_callback(_done)
    return task

async def enqueue_long_sub_job(ctx,chat_id,region,map_code,amount):
    if cooldown_text(chat_id,"stars_long_sub"):
        return False,cooldown_text(chat_id,"stars_long_sub")
    if chat_id in LONG_SUB_ACTIVE or stars_user_busy(chat_id):
        return False,"⚠️ عندك طلب قيد التنفيذ أو الانتظار حالياً."
    LONG_SUB_ACTIVE.add(chat_id)
    _track_long_sub_task(asyncio.create_task(run_long_sub_job(ctx,chat_id,region,map_code,amount)))
    return True,"🚀 <b>بدأت العملية.</b> سيتم تحديث حالة التنفيذ هنا."

async def long_safe_send(bot, chat_id, text, **kwargs):
    """Send long-sub messages without letting Telegram 400 errors stop the job."""
    try:
        return await bot.send_message(chat_id, text, **kwargs)
    except Exception as exc:
        logging.warning("long-sub send_message failed; retrying plain text: %s", exc)
        plain_kwargs = dict(kwargs)
        plain_kwargs.pop("parse_mode", None)
        plain_kwargs.pop("entities", None)
        try:
            return await bot.send_message(chat_id, text, **plain_kwargs)
        except Exception:
            logging.exception("long-sub plain send_message retry failed")
            return None


async def long_safe_edit(message, text, **kwargs):
    """Edit long-sub progress safely; fall back to plain text on Telegram 400."""
    try:
        return await message.edit_text(text, **kwargs)
    except Exception as exc:
        logging.warning("long-sub edit_message failed; retrying plain text: %s", exc)
        plain_kwargs = dict(kwargs)
        plain_kwargs.pop("parse_mode", None)
        plain_kwargs.pop("entities", None)
        try:
            return await message.edit_text(text, **plain_kwargs)
        except Exception:
            logging.exception("long-sub plain edit retry failed")
            return None


async def run_long_sub_job(ctx, chat_id, region, map_code, amount):
    deducted = 0
    progress_message = None
    executor = None
    good = []
    bad = []
    try:
        data = stars_core.load_data()
        u = stars_core.get_user(data, chat_id)
        points = int(u.get("points", 0))
        amount = int(amount)
        if amount <= 0:
            await long_safe_send(ctx.bot, chat_id, "❌ العدد غير صحيح.", reply_markup=home_button())
            return
        if points < amount:
            await long_safe_send(ctx.bot, chat_id, f"❌ نقاطك غير كافية.\n💰 رصيدك: <b>{points}</b>", reply_markup=home_button(), parse_mode="HTML")
            return

        lookup_code = map_code.lstrip("#")
        info, error = get_map_info(lookup_code)
        if error or not info:
            await long_safe_send(ctx.bot, 
                chat_id,
                "❌ رمز الخريطة غير صحيح أو الخريطة غير موجودة.\nلم تبدأ العملية ولم يتم خصم أي نقاط.",
                reply_markup=home_button(), parse_mode="HTML"
            )
            return

        u["points"] = points - amount
        stars_core.save_data(data)
        deducted = amount

        raw = stars_core.load_raw_accounts_file() or []
        accounts = []
        for rec in raw:
            if isinstance(rec, dict):
                uid = rec.get("uid")
                password = rec.get("password") or rec.get("pass")
                if uid is not None and password:
                    accounts.append({"record": rec, "u": str(uid), "p": str(password)})
        take = accounts[:amount]
        if not take:
            data = stars_core.load_data()
            u = stars_core.get_user(data, chat_id)
            u["points"] = int(u.get("points", 0)) + deducted
            stars_core.save_data(data)
            deducted = 0
            await long_safe_send(ctx.bot, chat_id, "❌ لا توجد حسابات متوفرة في acc.json.\n💰 تمت إعادة نقاطك.", reply_markup=home_button())
            return

        map_name = html.escape(str(info.get("name", "غير معروف")))
        progress_message = await long_safe_send(ctx.bot, 
            chat_id,
            f"📊 <b>حالة العملية</b>\n\n🗺️ الخريطة: <code>{html.escape(str(map_code))}</code>\n📌 الاسم: <b>{map_name}</b>\n🔑 النوع: <b>رمز طويل</b>\n📈 التقدم: <b>0</b> / <b>{len(take)}</b>\n📥 الاشتراكات: <b>0</b>\n❌ فشل: <b>0</b>",
            parse_mode="HTML"
        )

        def run_one(item):
            try:
                return bool(long_sub_core.run_task(item["u"], item["p"], region, "1", map_code))
            except BaseException as exc:
                logging.error("long subscription failed uid=%s: %s", item.get("u"), exc, exc_info=True)
                return False

        # Run workers in a separate executor and make sure an exception in one worker
        # can never terminate the bot's polling loop.
        loop = asyncio.get_running_loop()
        executor = ThreadPoolExecutor(max_workers=max(1, min(5, len(take))))
        future_map = {loop.run_in_executor(executor, run_one, item): item for item in take}
        while future_map:
            done_set, _ = await asyncio.wait(list(future_map.keys()), return_when=asyncio.FIRST_COMPLETED)
            for fut in done_set:
                item = future_map.pop(fut)
                try:
                    ok = bool(await fut)
                except BaseException as exc:
                    logging.error("long subscription future failed: %s", exc, exc_info=True)
                    ok = False
                (good if ok else bad).append(item)
                done = len(good) + len(bad)
                try:
                    await long_safe_edit(progress_message, 
                        f"📊 <b>حالة العملية</b>\n\n🗺️ الخريطة: <code>{html.escape(str(map_code))}</code>\n📌 الاسم: <b>{map_name}</b>\n🔑 النوع: <b>رمز طويل</b>\n📈 التقدم: <b>{done}</b> / <b>{len(take)}</b>\n📥 الاشتراكات: <b>{len(good)}</b>\n❌ فشل: <b>{len(bad)}</b>",
                        parse_mode="HTML"
                    )
                except Exception:
                    logging.exception("long-sub progress update failed")

        # At this point every account has finished. Send the final result BEFORE
        # any account-file cleanup, so a slow/failed cleanup cannot hide the result.
        refund = len(bad) + max(0, amount - len(take))
        data = stars_core.load_data()
        u = stars_core.get_user(data, chat_id)
        new_points = int(u.get("points", 0)) + refund
        final = (
            f"{'✅' if good else '❌'} <b>انتهت العملية</b>\n\n"
            f"🗺️ الخريطة: <code>{html.escape(str(map_code))}</code>\n"
            f"📌 الاسم: <b>{map_name}</b>\n"
            f"🔑 النوع: <b>رمز طويل</b>\n"
            f"📥 اشتراكات: <b>{len(good)}</b>\n"
            f"❌ فشل: <b>{len(bad)}</b>\n"
            f"💰 مسترجع: <b>{refund}</b>\n"
            f"💳 رصيدك: <b>{new_points}</b>"
        )
        try:
            await long_safe_edit(progress_message, final, reply_markup=home_button(), parse_mode="HTML")
        except Exception:
            await long_safe_send(ctx.bot, chat_id, final, reply_markup=home_button(), parse_mode="HTML")

        # Save points immediately; cleanup is isolated so it cannot crash the bot.
        u["points"] = new_points
        u["total_subs"] = int(u.get("total_subs", 0)) + len(good)
        stars_core.save_data(data)
        deducted = 0
        if good:
            set_feature_cooldown(chat_id, "stars_long_sub")

        async def safe_cleanup():
            try:
                if good:
                    await asyncio.to_thread(stars_core.consume_successful_accounts, [x["u"] for x in good])
                if bad:
                    await asyncio.to_thread(stars_core.move_failed_accounts_to_da, [x["record"] for x in bad])
            except Exception:
                logging.exception("long-sub account cleanup failed; bot will continue running")

        # Cleanup is best-effort and is never allowed to block Telegram polling.
        _track_long_sub_task(asyncio.create_task(safe_cleanup()))

        if good:
            try:
                await asyncio.wait_for(qualify_referral_and_notify(ctx, chat_id), timeout=10)
            except Exception:
                logging.exception("long-sub referral notification failed")
            try:
                await asyncio.wait_for(
                    notify_usage_group(ctx, u, "إضافة اشتراكات رمز طويل",
                                       f"الخريطة: {map_code} | المطلوب: {amount} | نجح: {len(good)} | فشل: {len(bad)}"),
                    timeout=10
                )
            except Exception:
                logging.exception("long-sub usage notification failed")

    except asyncio.CancelledError:
        raise
    except BaseException as exc:
        logging.error("LONG SUB JOB UNHANDLED ERROR: %s", exc, exc_info=True)
        if deducted:
            try:
                data = stars_core.load_data()
                u = stars_core.get_user(data, chat_id)
                u["points"] = int(u.get("points", 0)) + deducted
                stars_core.save_data(data)
            except Exception:
                logging.exception("long-sub refund failed")
        try:
            await long_safe_send(ctx.bot, 
                chat_id,
                "❌ حدث خطأ أثناء معالجة الطلب.\n💰 تمت إعادة النقاط المحجوزة.\n\nالبوت مستمر بالعمل.",
                reply_markup=home_button()
            )
        except Exception:
            logging.exception("could not report long-sub failure")
    finally:
        if executor is not None:
            try:
                executor.shutdown(wait=False, cancel_futures=False)
            except Exception:
                pass
        LONG_SUB_ACTIVE.discard(chat_id)

