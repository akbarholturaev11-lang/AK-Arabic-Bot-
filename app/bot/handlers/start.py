from datetime import datetime, timezone, timedelta

from aiogram import Router
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.services.onboarding_service import OnboardingService
from app.bot.utils.i18n import t
from app.bot.keyboards.main_menu import main_menu_keyboard
from app.bot.keyboards.onboarding import language_keyboard, level_keyboard
from app.bot.fsm.onboarding import OnboardingStates


router = Router()


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    session,
    command: CommandObject,
):
    service = OnboardingService(session)
    first_name = message.from_user.first_name if message.from_user and message.from_user.first_name else "Friend"

    referral_code = command.args if command and command.args else None

    user, created = await service.get_or_create_user(
        telegram_id=message.from_user.id,
        full_name=message.from_user.full_name if message.from_user else None,
        username=message.from_user.username if message.from_user else None,
        referral_code=referral_code,
    )

    await state.clear()

    if not created and user.language and user.level:
        user.learning_mode = "qa"
        user.voice_mode = "none"
        await session.commit()
        await message.answer(
            t("welcome_back", user.language, name=first_name),
            reply_markup=main_menu_keyboard(user.language),
        )
        return

    onboarding_msg = await message.answer(
        f"{t('welcome', user.language, name=first_name)}\n\n{t('choose_language', user.language)}",
        reply_markup=language_keyboard(),
    )

    await state.update_data(
        onboarding_message_id=onboarding_msg.message_id,
        first_name=first_name,
    )
    await state.set_state(OnboardingStates.choosing_language)


@router.callback_query(OnboardingStates.choosing_language)
async def process_language(callback: CallbackQuery, state: FSMContext, session):
    lang = callback.data.split(":")[1]

    service = OnboardingService(session)

    user, _ = await service.get_or_create_user(
        telegram_id=callback.from_user.id,
        full_name=callback.from_user.full_name if callback.from_user else None,
        username=callback.from_user.username if callback.from_user else None,
    )
    user.language = lang
    await session.commit()

    await callback.answer()

    data = await state.get_data()
    onboarding_message_id = data.get("onboarding_message_id")
    first_name = data.get("first_name", "Friend")

    try:
        if onboarding_message_id:
            await callback.bot.edit_message_text(
                chat_id=callback.message.chat.id,
                message_id=onboarding_message_id,
                text=f"{t('welcome', lang, name=first_name)}\n\n{t('choose_level', lang)}",
                reply_markup=level_keyboard(lang),
            )
    except Exception:
        pass

    await state.update_data(lang=lang)
    await state.set_state(OnboardingStates.choosing_level)


def _get_demo_lesson(level: str, lang: str) -> tuple:
    """Returns (display_text, ai_context) tuple."""

    challenges = {
        "beginner": {
            "tj": (
                "🎮 <b>Омода-ед? Бозӣ мекунем!</b>\n\n"
                "Ман ба шумо 3 калима медиҳам:\n\n"
                "✨ <b>مرحبا</b> · <b>شكرا</b> · <b>مع السلامة</b>\n\n"
                "Аз ин калимаҳо як ҷумла созед — хато ҳам бошад, бот тасҳеҳ мекунад 😄",
                "The user just started learning Arabic (beginner level). "
                "You gave them a challenge: make a sentence using مرحبا, شكرا, مع السلامة. "
                "Their next message is their attempt. Encourage them, correct gently, explain the words."
            ),
            "uz": (
                "🎮 <b>Tayyor bo'ldingizmi? O'yin boshlanadi!</b>\n\n"
                "Sizga 3 ta so'z beraman:\n\n"
                "✨ <b>مرحبا</b> · <b>شكرا</b> · <b>مع السلامة</b>\n\n"
                "Shu so'zlardan bitta gap tuzing — xato bo'lsa ham, bot tuzatadi 😄",
                "The user just started learning Arabic (beginner level). "
                "You gave them a challenge: make a sentence using مرحبا, شكرا, مع السلامة. "
                "Their next message is their attempt. Encourage them, correct gently, explain the words."
            ),
            "ru": (
                "🎮 <b>Готовы? Начинаем игру!</b>\n\n"
                "Даю вам 3 слова:\n\n"
                "✨ <b>مرحبا</b> · <b>شكرا</b> · <b>مع السلامة</b>\n\n"
                "Составьте из них предложение — ошибки не страшны, бот поправит 😄",
                "The user just started learning Arabic (beginner level). "
                "You gave them a challenge: make a sentence using مرحبا, شكرا, مع السلامة. "
                "Their next message is their attempt. Encourage them, correct gently, explain the words."
            ),
        },
        "hsk1": {
            "tj": (
                "🎯 <b>Arabcha A1 — Мушкилӣ надорад!</b>\n\n"
                "Ин 3 рақамро хонед:\n\n"
                "🔢 <b>ثلاثة</b> · <b>عشرة</b> · <b>مئة</b>\n\n"
                "Ҷумлае бо рақамҳо бисозед — масалан синнатон ё шумораи чизе 🕵️",
                "The user is Arabic A1 level. You gave them a challenge: "
                "make a sentence using Arabic numbers ثلاثة(3), عشرة(10), مئة(100). "
                "Their next message is their attempt. Correct and encourage."
            ),
            "uz": (
                "🎯 <b>Arabcha A1 — Qiyin emas!</b>\n\n"
                "Bu 3 raqamni o'qing:\n\n"
                "🔢 <b>ثلاثة</b> · <b>عشرة</b> · <b>مئة</b>\n\n"
                "Raqamlar bilan gap tuzing — masalan yoshingiz yoki biror narsa soni 🕵️",
                "The user is Arabic A1 level. You gave them a challenge: "
                "make a sentence using Arabic numbers ثلاثة(3), عشرة(10), مئة(100). "
                "Their next message is their attempt. Correct and encourage."
            ),
            "ru": (
                "🎯 <b>Арабский A1 — Это несложно!</b>\n\n"
                "Прочитайте эти 3 числа:\n\n"
                "🔢 <b>ثلاثة</b> · <b>عشرة</b> · <b>مئة</b>\n\n"
                "Составьте предложение с числами — например ваш возраст или количество чего-то 🕵️",
                "The user is Arabic A1 level. You gave them a challenge: "
                "make a sentence using Arabic numbers ثلاثة(3), عشرة(10), مئة(100). "
                "Their next message is their attempt. Correct and encourage."
            ),
        },
        "hsk2": {
            "tj": (
                "🕵️ <b>Arabcha A2 — Сир нигоҳ доред!</b>\n\n"
                "Дар ин ҷумла як иборае пинҳон аст:\n\n"
                "✨ <b>سعيد · بلقائك · جدا</b>\n\n"
                "Ин калимаҳоро дар як ҷумла ҷамъ кунед — ибораи машҳур ҳосил мешавад 😏",
                "The user is Arabic A2 level. You gave them a challenge: "
                "combine سعيد(happy), بلقائك(to meet you), جدا(very) into a sentence. "
                "The hidden phrase is سعيد جدا بلقائك. Their next message is their attempt. "
                "Reveal the famous phrase if they get close, explain it warmly."
            ),
            "uz": (
                "🕵️ <b>Arabcha A2 — Sir saqlang!</b>\n\n"
                "Bu so'zlarda mashhur ibora yashiringan:\n\n"
                "✨ <b>سعيد · بلقائك · جدا</b>\n\n"
                "Ulardan gap tuzing — nima hosil bo'lishini ko'ramiz 😏",
                "The user is Arabic A2 level. You gave them a challenge: "
                "combine سعيد(happy), بلقائك(to meet you), جدا(very) into a sentence. "
                "The hidden phrase is سعيد جدا بلقائك. Their next message is their attempt. "
                "Reveal the famous phrase if they get close, explain it warmly."
            ),
            "ru": (
                "🕵️ <b>Арабский A2 — Держите в тайне!</b>\n\n"
                "В этих словах спрятана знаменитая фраза:\n\n"
                "✨ <b>سعيد · بلقائك · جدا</b>\n\n"
                "Составьте из них предложение — посмотрим что получится 😏",
                "The user is Arabic A2 level. You gave them a challenge: "
                "combine سعيد(happy), بلقائك(to meet you), جدا(very) into a sentence. "
                "The hidden phrase is سعيد جدا بلقائك. Their next message is their attempt. "
                "Reveal the famous phrase if they get close, explain it warmly."
            ),
        },
        "hsk3": {
            "tj": (
                "🔥 <b>Arabcha B1 — Имтиҳони зудӣ!</b>\n\n"
                "Ин ҷумларо тарҷума кунед:\n\n"
                "✨ <b>كيف حالك اليوم؟</b>\n\n"
                "Ҷавобро ба арабӣ бинависед — ҳеҷ луғат истифода набаред 😤",
                "The user is Arabic B1 level. You gave them a challenge: "
                "translate كيف حالك اليوم؟ (How are you today?) and answer in Arabic without a dictionary. "
                "Their next message is their attempt. Evaluate their Arabic, correct errors, praise effort."
            ),
            "uz": (
                "🔥 <b>Arabcha B1 — Tezkor imtihon!</b>\n\n"
                "Bu jumlani tarjima qiling:\n\n"
                "✨ <b>كيف حالك اليوم؟</b>\n\n"
                "Javobni arabcha yozing — lug'atsiz 😤",
                "The user is Arabic B1 level. You gave them a challenge: "
                "translate كيف حالك اليوم؟ (How are you today?) and answer in Arabic without a dictionary. "
                "Their next message is their attempt. Evaluate their Arabic, correct errors, praise effort."
            ),
            "ru": (
                "🔥 <b>Арабский B1 — Быстрый тест!</b>\n\n"
                "Переведите это предложение:\n\n"
                "✨ <b>كيف حالك اليوم؟</b>\n\n"
                "Ответьте по-арабски — без словаря 😤",
                "The user is Arabic B1 level. You gave them a challenge: "
                "translate كيف حالك اليوم؟ (How are you today?) and answer in Arabic without a dictionary. "
                "Their next message is their attempt. Evaluate their Arabic, correct errors, praise effort."
            ),
        },
        "hsk4": {
            "tj": (
                "⚡ <b>Arabcha B2 — Устодро санҷем!</b>\n\n"
                "Ин ибораро дар як ҷумлаи мураккаб истифода баред:\n\n"
                "✨ <b>رغم أن... إلا أن...</b>\n\n"
                "Ҳарчи мавзуъ — аз зиндагии худатон мисол оред 🎓",
                "The user is Arabic B2 level. You gave them a challenge: "
                "use the grammar pattern رغم أن... إلا أن... (although...) in a complex sentence about their life. "
                "Their next message is their attempt. Analyze grammar deeply, suggest improvements."
            ),
            "uz": (
                "⚡ <b>Arabcha B2 — Ustani sinaylik!</b>\n\n"
                "Bu grammatik konstruktsiyani murakkab gapda ishlating:\n\n"
                "✨ <b>رغم أن... إلا أن...</b>\n\n"
                "Mavzu istalgan — o'z hayotingizdan misol keltiring 🎓",
                "The user is Arabic B2 level. You gave them a challenge: "
                "use the grammar pattern رغم أن... إلا أن... (although...) in a complex sentence about their life. "
                "Their next message is their attempt. Analyze grammar deeply, suggest improvements."
            ),
            "ru": (
                "⚡ <b>Арабский B2 — Проверим мастера!</b>\n\n"
                "Используйте эту конструкцию в сложном предложении:\n\n"
                "✨ <b>رغم أن... إلا أن...</b>\n\n"
                "Тема любая — возьмите пример из своей жизни 🎓",
                "The user is Arabic B2 level. You gave them a challenge: "
                "use the grammar pattern رغم أن... إلا أن... (although...) in a complex sentence about their life. "
                "Their next message is their attempt. Analyze grammar deeply, suggest improvements."
            ),
        },
    }

    level_key = level.lower().replace(" ", "").replace("_", "")
    lang_key = lang if lang in ("tj", "uz", "ru") else "ru"

    level_map = {
        "beginner": "beginner", "az0": "beginner",
        "hsk1": "hsk1", "hsk2": "hsk2", "hsk3": "hsk3", "hsk4": "hsk4",
    }
    mapped = level_map.get(level_key, "beginner")
    result = challenges.get(mapped, {}).get(lang_key)
    if result:
        return result
    return ("", "")


@router.callback_query(OnboardingStates.choosing_level)
async def process_level(callback: CallbackQuery, state: FSMContext, session):
    level = callback.data.split(":")[1]

    service = OnboardingService(session)

    user, _ = await service.get_or_create_user(
        telegram_id=callback.from_user.id,
        full_name=callback.from_user.full_name if callback.from_user else None,
        username=callback.from_user.username if callback.from_user else None,
    )
    now = datetime.now(timezone.utc)
    user.level = level
    user.learning_mode = "qa"
    user.voice_mode = "none"
    user.status = "active"
    user.start_date = now
    user.end_date = now + timedelta(hours=24)
    user.expiry_reminder_sent_at = None
    await session.commit()

    await callback.answer()

    data = await state.get_data()
    onboarding_message_id = data.get("onboarding_message_id")

    user_num = str(user.id)

    try:
        if onboarding_message_id:
            await callback.bot.delete_message(
                chat_id=callback.message.chat.id,
                message_id=onboarding_message_id,
            )
    except Exception:
        pass

    await callback.message.answer(
        t("onboarding_special_welcome", user.language, user_num=user_num),
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(user.language),
    )

    display_text, ai_context = _get_demo_lesson(level, user.language)

    if display_text:
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=display_text,
            parse_mode="HTML",
        )

    if ai_context:
        from app.repositories.message_repo import MessageRepository
        msg_repo = MessageRepository(session)
        await msg_repo.create(
            user_id=user.id,
            role="system",
            content=ai_context,
            content_type="onboarding_challenge",
        )
        await session.commit()

    await state.clear()
