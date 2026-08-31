# ---------- نظام النجوم والنقاط ----------
REGION_FLAGS_LOCAL=getattr(stars_core,"REGION_FLAGS",{})
REGION_URLS_LOCAL=getattr(stars_core,"REGION_URLS",{})

def sync_points_user(user):
    data=stars_core.load_data(); u=stars_core.get_user(data,user.id)
    u["name"]=user.full_name or ""; u["username"]=user.username or ""; stars_core.save_data(data); return data,u

DAILY_REWARD_POINTS = 10
DAILY_REWARD_SECONDS = 24 * 60 * 60

# ---------- Stars FIFO queue (max 3 waiting + 1 active) ----------
STARS_QUEUE_LIMIT = 3
STARS_QUEUE = []
STARS_QUEUE_LOCK = asyncio.Lock()
STARS_QUEUE_WORKER = None
STARS_ACTIVE_CHAT = None
STARS_TICKETS = 0

def stars_queue_position(chat_id):
    for i, item in enumerate(STARS_QUEUE):
        if item["chat_id"] == chat_id:
            return i + 1
    return 0

def stars_user_busy(chat_id):
    return STARS_ACTIVE_CHAT == chat_id or any(x["chat_id"] == chat_id for x in STARS_QUEUE)

def stars_queue_size():
    return len(STARS_QUEUE)

async def stars_queue_worker(ctx):
    global STARS_ACTIVE_CHAT, STARS_QUEUE_WORKER
    try:
        while STARS_QUEUE:
            item = STARS_QUEUE.pop(0)
            STARS_ACTIVE_CHAT = item["chat_id"]
            try:
                await ctx.bot.send_message(item["chat_id"], "🟢 <b>جاء دورك الآن</b>\n\n📊 ستظهر حالة التقدم هنا مع كل حساب تتم معالجته.", parse_mode="HTML")
                await run_star_job(ctx, item["chat_id"], item["action"], item["region"], item["map_code"], item["amount"])
            except asyncio.CancelledError:
                raise
            except Exception:
                logging.exception("stars queue item failed")
            finally:
                STARS_ACTIVE_CHAT = None
                # Refresh positions for remaining users.
                for idx, queued in enumerate(STARS_QUEUE, 1):
                    try:
                        await ctx.bot.send_message(queued["chat_id"], f"⏳ <b>حالة الطابور</b>\n\n📍 مركزك: <b>{idx}</b>\n👥 قبلك: <b>{idx-1}</b>", parse_mode="HTML")
                    except Exception:
                        logging.exception("queue position update failed")
    finally:
        STARS_QUEUE_WORKER = None

async def enqueue_star_job(ctx, chat_id, action, region, map_code, amount):
    global STARS_QUEUE_WORKER, STARS_TICKETS
    async with STARS_QUEUE_LOCK:
        if stars_user_busy(chat_id):
            pos = stars_queue_position(chat_id)
            return False, f"⚠️ عندك طلب قيد التنفيذ أو الانتظار حالياً.\n📍 مركزك بالطابور: <b>{pos}</b>"
        if len(STARS_QUEUE) >= STARS_QUEUE_LIMIT:
            return False, "⛔ الطابور ممتلئ حالياً.\n\nالحد الأقصى 3 أشخاص بالانتظار."
        STARS_TICKETS += 1
        ticket = STARS_TICKETS
        STARS_QUEUE.append({"ticket":ticket,"chat_id":chat_id,"action":action,"region":region,"map_code":map_code,"amount":amount})
        pos = len(STARS_QUEUE)
        if STARS_QUEUE_WORKER is None:
            STARS_QUEUE_WORKER = asyncio.create_task(stars_queue_worker(ctx))
    if STARS_ACTIVE_CHAT is None and pos == 1:
        return True, f"🟢 <b>سيبدأ طلبك الآن</b>\n\n🔢 رقم الطلب: <code>#{ticket}</code>"
    return True, f"⏳ <b>تمت إضافة طلبك للطابور</b>\n\n🔢 رقم الطلب: <code>#{ticket}</code>\n📍 مركزك: <b>{pos}</b>\n👥 قبلك: <b>{pos-1}</b>"

def daily_reward_status(user_id):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    last = float(u.get("daily_reward_at", 0) or 0)
    remaining = int(last + DAILY_REWARD_SECONDS - time.time())
    if remaining > 0:
        h, rem = divmod(remaining, 3600)
        m, sec = divmod(rem, 60)
        return False, f"{h:02d}:{m:02d}:{sec:02d}"
    return True, "00:00:00"

def claim_daily_reward(user_id):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    last = float(u.get("daily_reward_at", 0) or 0)
    if time.time() - last < DAILY_REWARD_SECONDS:
        return False, int(u.get("points", 0))
    u["points"] = int(u.get("points", 0)) + DAILY_REWARD_POINTS
    u["daily_reward_at"] = time.time()
    stars_core.save_data(data)
    return True, int(u["points"])


# ---------- نظام المكافآت الإضافية ----------
REFERRAL_REWARD_POINTS = 100
DAILY_CHALLENGE_REWARD = 20
DAILY_SPIN_SECONDS = 24 * 60 * 60
DAILY_SECRET_MAX_USERS = 50
DAILY_SECRET_REWARD = 100
DAILY_SPIN_REWARDS = [5, 10, 15, 20, 30, 50, 100]

def _day_key():
    return time.strftime("%Y-%m-%d")

def _user_data(user_id):
    data = stars_core.load_data()
    return data, stars_core.get_user(data, user_id)

def _save_user_fields(user_id, **fields):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    for k, v in fields.items():
        u[k] = v
    stars_core.save_data(data)
    return u

def add_points(user_id, amount):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    u["points"] = int(u.get("points", 0)) + int(amount)
    stars_core.save_data(data)
    return int(u["points"])

def referral_link(bot_username, user_id):
    return f"https://t.me/{bot_username}?start=ref_{user_id}"

def parse_referrer(update):
    msg = getattr(update, "message", None)
    if not msg or not getattr(msg, "text", None):
        return None
    parts = msg.text.strip().split(maxsplit=1)
    if len(parts) != 2:
        return None
    arg = parts[1].strip()
    if not arg.startswith("ref_"):
        return None
    raw = arg[4:]
    return int(raw) if raw.isdigit() else None

def set_referral_on_new_user(user_id, referrer_id):
    if not referrer_id or int(referrer_id) == int(user_id):
        return False
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    if u.get("referrer_id"):
        return False
    u["referrer_id"] = int(referrer_id)
    u["referral_verified"] = False
    u["referral_qualified"] = False
    u["referral_captcha"] = None
    stars_core.save_data(data)
    return True

def referral_pending(user_id):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    return bool(u.get("referrer_id")) and not bool(u.get("referral_verified"))

def create_math_captcha(user_id):
    a = random.randint(2, 20)
    b = random.randint(1, 20)
    op = random.choice(["+", "-"])
    if op == "+":
        answer = a + b
    else:
        if a < b:
            a, b = b, a
        answer = a - b
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    u["referral_captcha"] = {"question": f"{a} {op} {b}", "answer": answer, "created": time.time()}
    stars_core.save_data(data)
    return f"{a} {op} {b}"

def verify_referral_captcha(user_id, answer):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    cap = u.get("referral_captcha") or {}
    if not cap or str(answer).strip() != str(cap.get("answer")):
        return False
    u["referral_verified"] = True
    u["referral_captcha"] = None
    stars_core.save_data(data)
    return True

def qualify_referral(user_id):
    """تُستدعى عند أول استخدام فعلي بعد التحقق؛ المكافأة تُمنح مرة واحدة فقط."""
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    if not u.get("referrer_id") or not u.get("referral_verified") or u.get("referral_qualified"):
        return None
    # أي نشاط فعلي ناجح بعد التحقق يؤهل الدعوة.
    ref_id = int(u["referrer_id"])
    ref = stars_core.get_user(data, ref_id)
    ref["points"] = int(ref.get("points", 0)) + REFERRAL_REWARD_POINTS
    ref.setdefault("successful_referrals", 0)
    ref["successful_referrals"] += 1
    u["referral_qualified"] = True
    stars_core.save_data(data)
    return ref_id

async def qualify_referral_and_notify(context, user_id):
    """تؤهل الدعوة بعد أول استخدام فعلي وترسل إشعاراً لصاحب الرابط مرة واحدة."""
    ref_id = qualify_referral(user_id)
    if not ref_id:
        return None
    try:
        await context.bot.send_message(
            chat_id=ref_id,
            text=(
                "🎉 <b>إشعار دعوة جديدة</b>\n\n"
                "👤 أحد المستخدمين دخل البوت من رابط دعوتك وأكمل أول استخدام فعلي.\n"
                f"🎁 تمت إضافة <b>{REFERRAL_REWARD_POINTS}</b> نقطة إلى رصيدك.\n"
                "📊 يمكنك مشاهدة إحصائيات الدعوات من <b>إحصائيات حسابي</b>."
            ),
            parse_mode="HTML"
        )
    except Exception:
        logging.exception("could not notify referrer")
    return ref_id

def referral_text(user, bot_username):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user.id)
    link = referral_link(bot_username, user.id)
    successful = int(u.get("successful_referrals", 0))
    return (
        "👥 <b>رابط الدعوة</b>\n\n"
        "🔗 رابطك الخاص:\n"
        f"<code>{link}</code>\n\n"
        f"🎁 مكافأة الدعوة: <b>{REFERRAL_REWARD_POINTS}</b> نقطة\n"
        f"👥 الدعوات الناجحة: <b>{successful}</b>\n\n"
        "✅ تنحسب مكافأة الدعوة بعد أول استخدام فعلي للعضو الجديد."
    )

def daily_challenge_question():
    # سؤال يومي ثابت خلال نفس اليوم حتى لا يتغير أثناء المحاولة.
    seed = int(time.strftime("%Y%m%d"))
    rng = random.Random(seed)
    a = rng.randint(5, 40)
    b = rng.randint(2, 30)
    if a < b:
        a, b = b, a
    op = rng.choice(["+", "-", "×"])
    ans = a + b if op == "+" else a - b if op == "-" else a * b
    return f"{a} {op} {b}", ans

def claim_daily_challenge(user_id, answer):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    if u.get("daily_challenge_day") == _day_key():
        return False, "already", int(u.get("points", 0))
    _, correct = daily_challenge_question()
    if str(answer).strip() != str(correct):
        return False, "wrong", int(u.get("points", 0))
    u["points"] = int(u.get("points", 0)) + DAILY_CHALLENGE_REWARD
    u["daily_challenge_day"] = _day_key()
    stars_core.save_data(data)
    return True, "ok", int(u["points"])

def claim_daily_spin(user_id):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    last = float(u.get("daily_spin_at", 0) or 0)
    if time.time() - last < DAILY_SPIN_SECONDS:
        remain = int(last + DAILY_SPIN_SECONDS - time.time())
        h, rem = divmod(remain, 3600); m, sec = divmod(rem, 60)
        return False, 0, f"{h:02d}:{m:02d}:{sec:02d}"
    reward = random.choice(DAILY_SPIN_REWARDS)
    u["points"] = int(u.get("points", 0)) + reward
    u["daily_spin_at"] = time.time()
    stars_core.save_data(data)
    return True, reward, "00:00:00"

def daily_secret_code():
    # يتغير تلقائياً كل يوم. يمكن للأدمن نشره للمستخدمين.
    return "SECRET-" + hashlib.sha256(_day_key().encode()).hexdigest()[:8].upper()

def redeem_daily_secret(user_id, code):
    data = stars_core.load_data()
    u = stars_core.get_user(data, user_id)
    if u.get("daily_secret_day") == _day_key():
        return False, "already", 0
    if stars_core.clean_code(code) != stars_core.clean_code(daily_secret_code()):
        return False, "wrong", 0
    used = int(data.get("daily_secret_used", 0) or 0)
    if used >= DAILY_SECRET_MAX_USERS:
        return False, "full", 0
    u["points"] = int(u.get("points", 0)) + DAILY_SECRET_REWARD
    u["daily_secret_day"] = _day_key()
    data["daily_secret_used"] = used + 1
    stars_core.save_data(data)
    return True, "ok", int(u["points"])

def rewards_menu():
    return InlineKeyboardMarkup([
        [emoji_button(" انشر واربح", "publish:earn", "stars")],
        [emoji_button(" رابط دعوتي", "reward:referral", "account")],
        [emoji_button(" رجوع", "main:stars", "back")]
    ])

def stars_menu(user):
    _,u=sync_points_user(user); pts=int(u.get("points",0))
    text=(
        f" <b>إضافة نجوم</b>\n\n"
        f"💰 نقاطك الحالية: <b>{pts}</b>\n\n"
        "اختر الخدمة التي تريدها:"
    )
    kb=InlineKeyboardMarkup([
        [emoji_button(" إضافة اشتراكات","stars:sub","subs"), emoji_button(" إضافة اشتراكات رمز طويل","stars:long_sub","subs")],
        [emoji_button(" شراء بالنجوم","stars:buy","stars")],
        [emoji_button(" الأكواد","stars:codes","codes"), emoji_button(" انشر واربح","publish:earn","stars")],
        [emoji_button(" إحصائيات حسابي","stars:stats","mystats"), emoji_button(" رابط دعوتي","reward:referral","account")],
        [emoji_button(" الرئيسية","main:home","back")]
    ])
    return text,kb

