def main():
    token = BOT_TOKEN
    if not token:
        raise SystemExit("توكن البوت غير موجود — ضع BOT_TOKEN في متغيرات البيئة")
    app=Application.builder().token(token).post_init(post_init).build()
    app.add_handler(CommandHandler("start",start))
    app.add_handler(CommandHandler("admin",admin))
    app.add_handler(CommandHandler("cancel",cancel))
    app.add_handler(MessageHandler(filters.VIDEO,video_handler))
    app.add_handler(MessageHandler(filters.PHOTO,photo_handler))
    app.add_handler(MessageHandler(filters.Document.ALL,document))
    app.add_handler(PreCheckoutQueryHandler(precheckout_handler))
    app.add_handler(MessageHandler(filters.SUCCESSFUL_PAYMENT, successful_payment_handler))
    app.add_handler(CallbackQueryHandler(callbacks))
    # Dedicated public Stars text trigger. Keep it before the generic text handler.
    app.add_handler(MessageHandler(filters.Regex(r"^(?:\s*(?:ستار|ستارز|نجوم|إضافة\s+نجوم|اضافة\s+نجوم|star|stars)\s*)$"), stars_text_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND,text))
    app.add_error_handler(global_error_handler)
    app.run_polling(allowed_updates=Update.ALL_TYPES)
