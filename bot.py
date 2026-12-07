import os
import asyncio
import logging
from typing import Dict

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from cpm1_bulk_clone import (
    CPU_STOP_THRESHOLD,
    VPS_HOST,
    VPS_HOSTNAME,
    get_current_cpu_percent,
    run_bulk_clone,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

BOT_TOKEN = os.getenv("BOT_TOKEN", "9094037585:AAFn7uRiu3VJ6HKn12wCLEX2evQwt6K7oL8").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "7922103965").strip() or "7922103965")
DEFAULT_SOURCE_EMAIL = os.getenv("SOURCE_EMAIL", "").strip()
DEFAULT_SOURCE_PASSWORD = os.getenv("SOURCE_PASSWORD", "")

LANGS = ("ES", "EN", "PT", "RU", "TR", "ID")
user_lang: Dict[int, str] = {}
running_jobs: Dict[int, bool] = {}

UI_TEXT = {
    "ES": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Límite de parada: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Duplicar sin parar (hasta 375% CPU)",
        "btn_clone_n": "📦 Duplicar cantidad exacta",
        "btn_cpu": "📊 Ver CPU actual",
        "btn_lang": "🌐 Idioma",
        "ask_src_email": "Envía el <b>correo</b> de la cuenta origen CPM1 (o escribe <code>ENV</code>):",
        "ask_src_pass": "Envía la <b>contraseña</b> de la cuenta origen CPM1:",
        "ask_count": "Envía cuántas cuentas deseas duplicar (número entero mayor a 0):",
        "invalid_count": "Ingresa un número entero válido mayor a 0.",
        "already_running": "Ya hay una operación de duplicado en curso para tu usuario.",
        "started": "🚀 Iniciando duplicado CPM1 en <code>{host}</code>... Límite: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU actual: <b>{cpu:.1f}%</b> / Límite: <b>{limit:.0f}%</b>",
        "lang_updated": "Idioma actualizado a <b>{lang}</b>.",
        "no_admin": "🔒 Solo el administrador autorizado puede usar esta función.",
        "done_caption": "Cuentas CPM1 generadas ({count}) · Motivo: {reason}",
        "error": "❌ Error en la operación: {err}",
    },
    "EN": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Stop limit: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Clone continuously (up to 375% CPU)",
        "btn_clone_n": "📦 Clone exact count",
        "btn_cpu": "📊 Check CPU",
        "btn_lang": "🌐 Language",
        "ask_src_email": "Send CPM1 source account <b>email</b> (or type <code>ENV</code>):",
        "ask_src_pass": "Send CPM1 source account <b>password</b>:",
        "ask_count": "Send how many accounts to clone (integer > 0):",
        "invalid_count": "Enter a valid integer greater than 0.",
        "already_running": "A cloning job is already running.",
        "started": "🚀 Starting CPM1 clone on <code>{host}</code>... Limit: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU: <b>{cpu:.1f}%</b> / Limit: <b>{limit:.0f}%</b>",
        "lang_updated": "Language set to <b>{lang}</b>.",
        "no_admin": "🔒 Admin only.",
        "done_caption": "Generated CPM1 accounts ({count}) · Reason: {reason}",
        "error": "❌ Operation error: {err}",
    },
    "PT": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Limite de parada: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Clonar sem parar (até 375% CPU)",
        "btn_clone_n": "📦 Clonar quantidade exata",
        "btn_cpu": "📊 Ver CPU atual",
        "btn_lang": "🌐 Idioma",
        "ask_src_email": "Envie o <b>e-mail</b> da conta origem CPM1 (ou digite <code>ENV</code>):",
        "ask_src_pass": "Envie a <b>senha</b> da conta origem CPM1:",
        "ask_count": "Envie quantas contas deseja clonar (inteiro > 0):",
        "invalid_count": "Digite um número inteiro válido maior que 0.",
        "already_running": "Já existe uma operação em andamento.",
        "started": "🚀 Iniciando clonagem CPM1 em <code>{host}</code>... Limite: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU: <b>{cpu:.1f}%</b> / Limite: <b>{limit:.0f}%</b>",
        "lang_updated": "Idioma alterado para <b>{lang}</b>.",
        "no_admin": "🔒 Apenas o administrador.",
        "done_caption": "Contas CPM1 geradas ({count}) · Motivo: {reason}",
        "error": "❌ Erro na operação: {err}",
    },
    "RU": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Лимит: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Клонировать без остановки (до 375% CPU)",
        "btn_clone_n": "📦 Клонировать точное число",
        "btn_cpu": "📊 Текущий CPU",
        "btn_lang": "🌐 Язык",
        "ask_src_email": "Введите <b>email</b> исходного аккаунта CPM1 (или <code>ENV</code>):",
        "ask_src_pass": "Введите <b>пароль</b> исходного аккаунта CPM1:",
        "ask_count": "Сколько аккаунтов клонировать (целое > 0):",
        "invalid_count": "Введите корректное целое число больше 0.",
        "already_running": "Операция уже выполняется.",
        "started": "🚀 Запуск CPM1 на <code>{host}</code>... Лимит: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU: <b>{cpu:.1f}%</b> / Лимит: <b>{limit:.0f}%</b>",
        "lang_updated": "Язык: <b>{lang}</b>.",
        "no_admin": "🔒 Только для администратора.",
        "done_caption": "Создано аккаунтов CPM1 ({count}) · Причина: {reason}",
        "error": "❌ Ошибка: {err}",
    },
    "TR": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Durdurma sınırı: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Durmadan klonla (%375 CPU'ya kadar)",
        "btn_clone_n": "📦 Tam sayı klonla",
        "btn_cpu": "📊 Anlık CPU",
        "btn_lang": "🌐 Dil",
        "ask_src_email": "CPM1 kaynak hesap <b>e-postasını</b> yazın (veya <code>ENV</code>):",
        "ask_src_pass": "CPM1 kaynak hesap <b>şifresini</b> yazın:",
        "ask_count": "Kaç hesap klonlansın (0'dan büyük tam sayı):",
        "invalid_count": "0'dan büyük geçerli bir sayı girin.",
        "already_running": "İşlem zaten sürüyor.",
        "started": "🚀 CPM1 klonlama başlıyor <code>{host}</code>... Sınır: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU: <b>{cpu:.1f}%</b> / Sınır: <b>{limit:.0f}%</b>",
        "lang_updated": "Dil: <b>{lang}</b>.",
        "no_admin": "🔒 Yalnızca yönetici.",
        "done_caption": "Oluşturulan CPM1 hesapları ({count}) · Sebep: {reason}",
        "error": "❌ Hata: {err}",
    },
    "ID": {
        "title": "⚡ <b>THEMOY / ELMAGODEV CPM1</b>",
        "subtitle": "VPS <code>{host}</code> ({hostname}) · Batas berhenti: <b>{limit:.0f}% CPU</b>.",
        "btn_clone_inf": "♾️ Kloning tanpa henti (hingga 375% CPU)",
        "btn_clone_n": "📦 Kloning jumlah tertentu",
        "btn_cpu": "📊 Cek CPU saat ini",
        "btn_lang": "🌐 Bahasa",
        "ask_src_email": "Kirim <b>email</b> akun sumber CPM1 (atau ketik <code>ENV</code>):",
        "ask_src_pass": "Kirim <b>password</b> akun sumber CPM1:",
        "ask_count": "Berapa jumlah akun yang dikloning (angka bulat > 0):",
        "invalid_count": "Masukkan angka bulat valid lebih dari 0.",
        "already_running": "Proses sedang berjalan.",
        "started": "🚀 Memulai CPM1 di <code>{host}</code>... Batas: <b>{limit:.0f}% CPU</b>.",
        "cpu_now": "📊 VPS <code>{host}</code> · CPU: <b>{cpu:.1f}%</b> / Batas: <b>{limit:.0f}%</b>",
        "lang_updated": "Bahasa: <b>{lang}</b>.",
        "no_admin": "🔒 Khusus admin.",
        "done_caption": "Akun CPM1 dibuat ({count}) · Alasan: {reason}",
        "error": "❌ Kesalahan: {err}",
    },
}


class CloneStates(StatesGroup):
    waiting_src_email = State()
    waiting_src_pass = State()
    waiting_count = State()


def get_lang(user_id: int) -> str:
    return user_lang.get(user_id, "ES")


def tr(user_id: int, key: str) -> str:
    lang = get_lang(user_id)
    return UI_TEXT.get(lang, UI_TEXT["ES"]).get(key, UI_TEXT["ES"][key])


def is_admin(user_id: int) -> bool:
    return int(user_id) == int(ADMIN_ID)


def main_menu_keyboard(user_id: int) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=tr(user_id, "btn_clone_inf"), callback_data="clone:inf")],
        [InlineKeyboardButton(text=tr(user_id, "btn_clone_n"), callback_data="clone:n")],
        [
            InlineKeyboardButton(text=tr(user_id, "btn_cpu"), callback_data="sys:cpu"),
            InlineKeyboardButton(text=tr(user_id, "btn_lang"), callback_data="sys:lang"),
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def lang_keyboard() -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=code, callback_data=f"setlang:{code}") for code in LANGS]
    return InlineKeyboardMarkup(inline_keyboard=[buttons[:3], buttons[3:]])


dp = Dispatcher()


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    uid = message.from_user.id
    text = (
        f"{tr(uid, 'title')}
"
        f"{tr(uid, 'subtitle').format(host=VPS_HOST, hostname=VPS_HOSTNAME, limit=CPU_STOP_THRESHOLD)}"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=main_menu_keyboard(uid))


@dp.message(Command("cpu"))
async def cmd_cpu(message: Message):
    uid = message.from_user.id
    cpu = await asyncio.to_thread(get_current_cpu_percent)
    await message.answer(
        tr(uid, "cpu_now").format(host=VPS_HOST, cpu=cpu, limit=CPU_STOP_THRESHOLD),
        parse_mode="HTML",
    )


@dp.callback_query(F.data == "sys:cpu")
async def cb_cpu(callback: CallbackQuery):
    uid = callback.from_user.id
    cpu = await asyncio.to_thread(get_current_cpu_percent)
    await callback.message.answer(
        tr(uid, "cpu_now").format(host=VPS_HOST, cpu=cpu, limit=CPU_STOP_THRESHOLD),
        parse_mode="HTML",
    )
    await callback.answer()


@dp.callback_query(F.data == "sys:lang")
async def cb_lang(callback: CallbackQuery):
    await callback.message.answer("🌐 ES / EN / PT / RU / TR / ID", reply_markup=lang_keyboard())
    await callback.answer()


@dp.callback_query(F.data.startswith("setlang:"))
async def cb_setlang(callback: CallbackQuery):
    uid = callback.from_user.id
    code = callback.data.split(":", 1)[1]
    if code in LANGS:
        user_lang[uid] = code
    await callback.message.answer(
        tr(uid, "lang_updated").format(lang=get_lang(uid)),
        parse_mode="HTML",
        reply_markup=main_menu_keyboard(uid),
    )
    await callback.answer()


@dp.callback_query(F.data.in_({"clone:inf", "clone:n"}))
async def cb_clone_start(callback: CallbackQuery, state: FSMContext):
    uid = callback.from_user.id
    if not is_admin(uid):
        await callback.message.answer(tr(uid, "no_admin"))
        await callback.answer()
        return
    if running_jobs.get(uid):
        await callback.message.answer(tr(uid, "already_running"))
        await callback.answer()
        return
    mode = callback.data.split(":", 1)[1]
    await state.update_data(mode=mode)
    if DEFAULT_SOURCE_EMAIL and DEFAULT_SOURCE_PASSWORD:
        await state.update_data(src_email=DEFAULT_SOURCE_EMAIL, src_pass=DEFAULT_SOURCE_PASSWORD)
        if mode == "n":
            await state.set_state(CloneStates.waiting_count)
            await callback.message.answer(tr(uid, "ask_count"), parse_mode="HTML")
        else:
            await state.clear()
            await launch_clone_job(callback.message, uid, DEFAULT_SOURCE_EMAIL, DEFAULT_SOURCE_PASSWORD, None)
    else:
        await state.set_state(CloneStates.waiting_src_email)
        await callback.message.answer(tr(uid, "ask_src_email"), parse_mode="HTML")
    await callback.answer()


@dp.message(CloneStates.waiting_src_email)
async def state_src_email(message: Message, state: FSMContext):
    uid = message.from_user.id
    raw = (message.text or "").strip()
    if raw.upper() == "ENV" and DEFAULT_SOURCE_EMAIL and DEFAULT_SOURCE_PASSWORD:
        data = await state.get_data()
        mode = data.get("mode", "inf")
        await state.update_data(src_email=DEFAULT_SOURCE_EMAIL, src_pass=DEFAULT_SOURCE_PASSWORD)
        if mode == "n":
            await state.set_state(CloneStates.waiting_count)
            await message.answer(tr(uid, "ask_count"), parse_mode="HTML")
        else:
            await state.clear()
            await launch_clone_job(message, uid, DEFAULT_SOURCE_EMAIL, DEFAULT_SOURCE_PASSWORD, None)
        return
    await state.update_data(src_email=raw)
    await state.set_state(CloneStates.waiting_src_pass)
    await message.answer(tr(uid, "ask_src_pass"), parse_mode="HTML")


@dp.message(CloneStates.waiting_src_pass)
async def state_src_pass(message: Message, state: FSMContext):
    uid = message.from_user.id
    src_pass = (message.text or "").strip()
    data = await state.get_data()
    src_email = (data.get("src_email") or "").strip()
    mode = data.get("mode", "inf")
    if mode == "n":
        await state.update_data(src_pass=src_pass)
        await state.set_state(CloneStates.waiting_count)
        await message.answer(tr(uid, "ask_count"), parse_mode="HTML")
    else:
        await state.clear()
        await launch_clone_job(message, uid, src_email, src_pass, None)


@dp.message(CloneStates.waiting_count)
async def state_count(message: Message, state: FSMContext):
    uid = message.from_user.id
    txt = (message.text or "").strip()
    if not txt.isdigit() or int(txt) <= 0:
        await message.answer(tr(uid, "invalid_count"))
        return
    target_count = int(txt)
    data = await state.get_data()
    src_email = (data.get("src_email") or "").strip()
    src_pass = (data.get("src_pass") or "").strip()
    await state.clear()
    await launch_clone_job(message, uid, src_email, src_pass, target_count)


async def launch_clone_job(message: Message, uid: int, src_email: str, src_pass: str, target_count):
    if running_jobs.get(uid):
        await message.answer(tr(uid, "already_running"))
        return
    running_jobs[uid] = True
    status_msg = await message.answer(
        tr(uid, "started").format(host=VPS_HOST, limit=CPU_STOP_THRESHOLD),
        parse_mode="HTML",
    )
    loop = asyncio.get_running_loop()
    last_edit = [0.0]

    def on_progress(created: int, total, cpu_pct: float, text: str):
        now = loop.time()
        if now - last_edit[0] < 1.5:
            return
        last_edit[0] = now
        try:
            asyncio.run_coroutine_threadsafe(status_msg.edit_text(text), loop)
        except Exception:
            pass

    try:
        res = await asyncio.to_thread(
            run_bulk_clone,
            src_email=src_email,
            src_pass=src_pass,
            target_count=target_count,
            progress_cb=on_progress,
            cpu_threshold=CPU_STOP_THRESHOLD,
            max_workers=10,
        )
        accounts = res.get("accounts") or []
        reason = res.get("stop_reason", "done")
        await status_msg.edit_text(res.get("message", "Finished."))
        if accounts:
            content = ("
".join(accounts) + "
").encode("utf-8")
            doc = BufferedInputFile(content, filename="generated_accounts.txt")
            await message.answer_document(
                document=doc,
                caption=tr(uid, "done_caption").format(count=len(accounts), reason=reason),
            )
    except Exception as exc:
        logging.exception("Clone error")
        await status_msg.edit_text(tr(uid, "error").format(err=str(exc)[:180]))
    finally:
        running_jobs[uid] = False


async def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is required.")
    bot = Bot(token=BOT_TOKEN)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
