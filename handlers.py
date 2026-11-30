import asyncio
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message
from pyrogram.errors import PhoneCodeInvalid, PhoneCodeExpired
from app.config import settings
from app import database
from app.account_manager import begin_login, submit_code, submit_password, close_pending
from app.vc_manager import join_all_accounts

router = Router()
_login_state = {}

def is_owner(message: Message) -> bool:
    return bool(message.from_user and message.from_user.id == settings.owner_id)

async def deny(message: Message):
    await message.answer("ဒီ Bot ကို Owner တစ်ဦးတည်းသာ အသုံးပြုနိုင်ပါတယ်။")

@router.message(Command("start"))
async def start(message: Message):
    if not is_owner(message):
        return await deny(message)
    await message.answer(
        "👑 KOAP VC Manager v2\\n\\n"
        "/addaccount — Telegram account login\\n"
        "/accounts — သိမ်းထားသော account များ\\n"
        "/remove ID — account ဖယ်ရှားရန်\\n"
        "/joinall LINK — account အားလုံးဖြင့် group VC ဝင်ရန်\\n"
        "/cancel — လက်ရှိ login ပယ်ဖျက်ရန်"
    )

@router.message(Command("addaccount"))
async def add_account(message: Message):
    if not is_owner(message):
        return await deny(message)
    if not settings.api_id or not settings.api_hash:
        return await message.answer("Hosting မှာ API_ID နဲ့ API_HASH ကို အရင်ထည့်ပါ။")
    if await database.count_accounts() >= settings.max_accounts:
        return await message.answer(f"Account အများဆုံး {settings.max_accounts} ခုသာ ထည့်နိုင်ပါတယ်။")
    _login_state[message.from_user.id] = "phone"
    await message.answer("Login ဝင်မည့် Telegram ဖုန်းနံပါတ်ကို country code နဲ့ပို့ပါ။ ဥပမာ +959...")

@router.message(Command("cancel"))
async def cancel(message: Message):
    if not is_owner(message):
        return await deny(message)
    await close_pending(message.from_user.id)
    _login_state.pop(message.from_user.id, None)
    await message.answer("Login လုပ်ငန်းစဉ် ပယ်ဖျက်ပြီးပါပြီ။")

@router.message(Command("accounts"))
async def accounts(message: Message):
    if not is_owner(message):
        return await deny(message)
    rows = await database.list_accounts()
    if not rows:
        return await message.answer("Account မရှိသေးပါ။ /addaccount နဲ့ စတင်ပါ။")
    lines = ["📋 Saved Accounts"]
    for account_id, phone, created in rows:
        lines.append(f"ID {account_id} — {phone} — {created}")
    await message.answer("\\n".join(lines))

@router.message(Command("remove"))
async def remove(message: Message):
    if not is_owner(message):
        return await deny(message)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("အသုံးပြုပုံ: /remove 3")
    await database.delete_account(int(parts[1]))
    await message.answer("သတ်မှတ်ထားသော Account ကို ဖယ်ရှားပြီးပါပြီ။")

@router.message(Command("joinall"))
async def joinall(message: Message):
    if not is_owner(message):
        return await deny(message)
    parts = (message.text or "").split(maxsplit=1)
    if len(parts) != 2:
        return await message.answer("အသုံးပြုပုံ: /joinall https://t.me/yourgroup")
    await message.answer("Account များကို တစ်ခုချင်းစီ ချိတ်ဆက်နေပါတယ်။")
    try:
        results = await join_all_accounts(parts[1].strip())
        text = ["🎙️ VC Result"]
        text.extend(f"{phone}: {status}" for phone, status in results)
        await message.answer("\\n".join(text))
    except Exception as exc:
        await message.answer(f"VC လုပ်ဆောင်မှု မအောင်မြင်ပါ: {type(exc).__name__}: {exc}")

@router.message(F.text)
async def login_flow(message: Message):
    if not is_owner(message):
        return
    uid = message.from_user.id
    state = _login_state.get(uid)
    if not state:
        return
    try:
        # Remove sensitive login inputs from the bot chat where Telegram permits it.
        incoming_text = message.text
        if state in ("code", "password"):
            try:
                await message.delete()
            except Exception:
                pass
        if state == "phone":
            phone = incoming_text.strip()
            if not phone.startswith("+") or not phone[1:].replace(" ", "").isdigit():
                return await message.answer("ဖုန်းနံပါတ်ကို + နဲ့စပြီး မှန်ကန်စွာ ပို့ပါ။")
            await begin_login(uid, phone)
            _login_state[uid] = "code"
            await message.answer("Telegram ကပို့တဲ့ Login Code ကို ဒီနေရာမှာပို့ပါ။")
        elif state == "code":
            result = await submit_code(uid, incoming_text)
            if result == "PASSWORD_REQUIRED":
                _login_state[uid] = "password"
                await message.answer("Two-Step Verification Password ကို ပို့ပါ။")
            else:
                _login_state.pop(uid, None)
                await message.answer(f"✅ Account {result} အောင်မြင်စွာ သိမ်းဆည်းပြီးပါပြီ။")
        elif state == "password":
            phone = await submit_password(uid, incoming_text)
            _login_state.pop(uid, None)
            await message.answer(f"✅ Account {phone} အောင်မြင်စွာ သိမ်းဆည်းပြီးပါပြီ။")
    except (PhoneCodeInvalid, PhoneCodeExpired):
        await message.answer("Code မှားနေသည် သို့မဟုတ် သက်တမ်းကုန်နေသည်။ Code အသစ်တောင်းရန် /cancel ပြီး /addaccount ပြန်လုပ်ပါ။")
        await close_pending(uid)
        _login_state.pop(uid, None)
    except Exception as exc:
        await close_pending(uid)
        _login_state.pop(uid, None)
        await message.answer(f"Login Error: {type(exc).__name__}: {exc}")
