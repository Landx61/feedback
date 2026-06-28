import asyncio
import re
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove

# Ваши данные внесены обратно
TOKEN = "8587558847:AAHekvmZbDXgywbgQEI1XFS62XlMt8tmJvE"
ADMIN_ID = 5347738899  

bot = Bot(token=TOKEN)
dp = Dispatcher()

# Определяем состояния для пользователя
class Form(StatesGroup):
    choosing_type = State()        # Выбор режима (анонимно/открыто)
    waiting_for_message = State()  # Ожидание отправки сообщения

# Клавиатура выбора режима
type_keyboard = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🔒 Анонимно"), KeyboardButton(text="🔓 Открыто (показать профиль)")]
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

# Приветствие
@dp.message(Command("start"))
async def start_cmd(message: types.Message, state: FSMContext):
    await state.clear()
    if message.from_user.id == ADMIN_ID:
        await message.answer("🤖 Бот запущен и готов к пересылке сообщений!")
    else:
        await message.answer(
            "👋 Привет! Если у вас спамблок, вы можете написать владельцу через этого бота.\n\n"
            "Выбери, как отправить сообщение 👇",
            reply_markup=type_keyboard
        )
        await state.set_state(Form.choosing_type)

# Обработка выбора режима
@dp.message(Form.choosing_type, F.text.in_(["🔒 Анонимно", "🔓 Открыто (показать профиль)"]))
async def process_type_choice(message: types.Message, state: FSMContext):
    is_anonymous = message.text == "🔒 Анонимно"
    await state.update_data(is_anonymous=is_anonymous)
    
    await message.answer(
        "📝 Отлично! Теперь отправьте ваше сообщение (текст, фото или документ), и я передам его.",
        reply_markup=ReplyKeyboardRemove()
    )
    await state.set_state(Form.waiting_for_message)

@dp.message(Form.choosing_type)
async def process_type_choice_invalid(message: types.Message):
    await message.answer("Пожалуйста, выберите один из вариантов, нажав на кнопку ниже 👇", reply_markup=type_keyboard)

# Получение сообщения от пользователя и отправка администратору
@dp.message(Form.waiting_for_message)
async def forward_to_admin(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    is_anonymous = user_data.get("is_anonymous", False)
    
    # Формируем текст уведомления в зависимости от анонимности
    if is_anonymous:
        text_header = (
            f"📩 **Новое сообщение (АНОНИМНО)**\n"
            f"🆔 ID: `{message.from_user.id}`\n\n"
            f"👇 Чтобы ответить, сделайте REPLY (Ответить) на ЭТО сообщение."
        )
    else:
        username = f"@{message.from_user.username}" if message.from_user.username else "нет юзернейма"
        text_header = (
            f"📩 **Новое сообщение (ОТКРЫТО)**\n"
            f"👤 Имя: {message.from_user.full_name}\n"
            f"🔗 Юзернейм: {username}\n"
            f"🆔 ID: `{message.from_user.id}`\n\n"
            f"👇 Чтобы ответить, сделайте REPLY (Ответить) на ЭТО сообщение."
        )
    
    # Отправляем техническое уведомление админу
    await message.bot.send_message(
        chat_id=ADMIN_ID,
        text=text_header,
        parse_mode="Markdown"
    )
    # Копируем само сообщение пользователя админу
    await message.copy_to(chat_id=ADMIN_ID)
    
    await message.answer("✅ Ваше сообщение успешно отправлено владельцу!")
    await state.clear()

# Пересылка ответа админа обратно пользователю
@dp.message(F.chat.id == ADMIN_ID, F.reply_to_message)
async def reply_to_user(message: types.Message):
    reply_text = message.reply_to_message.text or message.reply_to_message.caption
    
    if not reply_text:
        await message.answer("❌ Ошибка: Отвечайте именно на текстовое уведомление, где указан ID.")
        return

    # Жесткий и надежный поиск ID по строке "🆔 ID: число"
    match = re.search(r"🆔 ID:\s*`?(\d+)`?", reply_text)
    
    if match:
        user_id = int(match.group(1))
        try:
            await message.copy_to(chat_id=user_id)
            await message.answer("✅ Ответ успешно отправлен пользователю!")
        except Exception as e:
            await message.answer(f"❌ Не удалось отправить сообщение. Ошибка: {e}")
    else:
        await message.answer("❌ Не удалось найти ID пользователя в сообщении. Убедитесь, что вы отвечаете на техническое уведомление.")

async def main():
    print("Бот успешно запущен и готов к работе!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())


