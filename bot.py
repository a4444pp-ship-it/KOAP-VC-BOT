import logging
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, filters
)

TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
DB_PATH = os.getenv("DB_PATH", "data/koap_vc_manager.sqlite3")
LINK_RE = re.compile(r"https?://(?:t\.me|telegram\.me)/[^\s]+", re.I)

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("koap-vc-manager")


def connect():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            label TEXT NOT NULL UNIQUE,
            note TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS link_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            link TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL,
            closed_at TEXT DEFAULT ''
        )""")
        c.execute("""CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            details TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )""")


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def audit(action, details=""):
    with connect() as c:
        c.execute(
            "INSERT INTO audit_log(action, details, created_at) VALUES(?,?,?)",
            (action, details[:500], now()),
        )


def owner(update: Update):
    u = update.effective_user
    return bool(u and OWNER_ID and u.id == OWNER_ID)


async def guard(update: Update):
    if not owner(update):
        msg = update.effective_message
        if msg:
            await msg.reply_text("ဒီ Bot ကို Owner သာ အသုံးပြုနိုင်ပါတယ်။")
        return False
    return True


def menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("👤 Account Registry", callback_data="accounts"),
         InlineKeyboardButton("➕ Add Account Label", callback_data="add_help")],
        [InlineKeyboardButton("🔗 Link Requests", callback_data="requests"),
         InlineKeyboardButton("📊 Dashboard", callback_data="stats")],
        [InlineKeyboardButton("ℹ️ Help", callback_data="help")],
    ])


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    await update.effective_message.reply_text(
        "မင်္ဂလာပါ။ KOAP VC Manager မှ ကြိုဆိုပါတယ်။\n"
        "ဒီ Bot က ကိုယ်ပိုင် Account စာရင်းနဲ့ Group Link Request တွေကို စီမံပေးပါတယ်။\n\n"
        "မှတ်ချက် — Telegram OTP၊ 2FA Password၊ Session String များကို မတောင်းခံ/မသိမ်းဆည်းပါ။\n"
        "VC အတွင်း အကောင့်များကို အလိုအလျောက် အစုလိုက်ဝင်စေခြင်း မပါဝင်ပါ။",
        reply_markup=menu()
    )


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    await update.effective_message.reply_text(
        "Commands:\n"
        "/start — Main Menu\n"
        "/addaccount <label> — Account label ထည့်ရန်\n"
        "/accounts — Account စာရင်း\n"
        "/removeaccount <id> — စာရင်းမှဖယ်ရန်\n"
        "/requests — Group Link Requests\n"
        "/close <id> — Request ပိတ်ရန်\n"
        "/stats — Dashboard အကျဉ်း\n"
        "/cancel — လက်ရှိ input ကို ပယ်ဖျက်ရန်\n\n"
        "Group Link တစ်ခုကို Bot ဆီပို့ပါ။ Pending request အဖြစ် သိမ်းပေးပါမယ်။"
    )


async def add_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    label = " ".join(context.args).strip()
    if not label:
        await update.effective_message.reply_text("အသုံးပြုပုံ: /addaccount MyAccount-01")
        return
    try:
        with connect() as c:
            cur = c.execute(
                "INSERT INTO accounts(label, created_at) VALUES(?,?)",
                (label[:80], now())
            )
        audit("account_label_added", f"id={cur.lastrowid}; label={label[:80]}")
        await update.effective_message.reply_text(f"ထည့်ပြီးပါပြီ။ ID #{cur.lastrowid}: {label[:80]}")
    except sqlite3.IntegrityError:
        await update.effective_message.reply_text("ဒီ Label ရှိပြီးသားပါ။")


async def list_accounts(message):
    with connect() as c:
        rows = c.execute("SELECT id,label,created_at FROM accounts ORDER BY id").fetchall()
    if not rows:
        await message.reply_text("Account Label မရှိသေးပါ။\n/addaccount MyAccount-01")
        return
    text = ["👤 Account Registry (Label များသာ)"]
    text.extend(f"#{r['id']} — {r['label']}" for r in rows)
    text.append("\nဖယ်ရန်: /removeaccount ID")
    await message.reply_text("\n".join(text))


async def accounts_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await guard(update):
        await list_accounts(update.effective_message)


async def remove_account(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("အသုံးပြုပုံ: /removeaccount 2")
        return
    with connect() as c:
        cur = c.execute("DELETE FROM accounts WHERE id=?", (int(context.args[0]),))
    if cur.rowcount:
        audit("account_label_removed", f"id={context.args[0]}")
        await update.effective_message.reply_text("Account Label ဖယ်ရှားပြီးပါပြီ။")
    else:
        await update.effective_message.reply_text("အဲဒီ ID မတွေ့ပါ။")


async def requests_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    with connect() as c:
        rows = c.execute(
            "SELECT id,link,status,created_at FROM link_requests ORDER BY id DESC LIMIT 25"
        ).fetchall()
    if not rows:
        await update.effective_message.reply_text("Group Link Request မရှိသေးပါ။")
        return
    lines = ["🔗 နောက်ဆုံး Request ၂၅ ခု"]
    for r in rows:
        lines.append(f"#{r['id']} [{r['status']}] {r['link']}")
    await update.effective_message.reply_text("\n".join(lines))


async def close_request(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    if not context.args or not context.args[0].isdigit():
        await update.effective_message.reply_text("အသုံးပြုပုံ: /close 3")
        return
    with connect() as c:
        cur = c.execute(
            "UPDATE link_requests SET status='closed', closed_at=? WHERE id=? AND status='pending'",
            (now(), int(context.args[0]))
        )
    if cur.rowcount:
        audit("link_request_closed", f"id={context.args[0]}")
        await update.effective_message.reply_text("Request ပိတ်ပြီးပါပြီ။")
    else:
        await update.effective_message.reply_text("Pending Request ID မတွေ့ပါ။")


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    with connect() as c:
        ac = c.execute("SELECT COUNT(*) n FROM accounts").fetchone()["n"]
        pending = c.execute("SELECT COUNT(*) n FROM link_requests WHERE status='pending'").fetchone()["n"]
        total = c.execute("SELECT COUNT(*) n FROM link_requests").fetchone()["n"]
    await update.effective_message.reply_text(
        f"📊 KOAP Dashboard\n\nAccount Labels: {ac}\n"
        f"Pending Link Requests: {pending}\nTotal Link Requests: {total}"
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await guard(update):
        return
    text = update.effective_message.text or ""
    match = LINK_RE.search(text)
    if not match:
        await update.effective_message.reply_text(
            "Telegram Group Link တစ်ခု ပို့ပေးပါ၊ သို့မဟုတ် /help ကိုနှိပ်ပါ။"
        )
        return
    link = match.group(0).rstrip(".,);]")
    with connect() as c:
        cur = c.execute(
            "INSERT INTO link_requests(link,status,created_at) VALUES(?,'pending',?)",
            (link, now())
        )
    audit("group_link_received", f"request_id={cur.lastrowid}")
    await update.effective_message.reply_text(
        f"✅ Link Request သိမ်းပြီးပါပြီ။ ID #{cur.lastrowid}\n"
        "Owner က စစ်ဆေးပြီး ကိုယ်တိုင်ဆက်လက်လုပ်ဆောင်နိုင်ပါတယ်။"
    )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if not owner(update):
        await q.edit_message_text("Owner သာ အသုံးပြုနိုင်ပါတယ်။")
        return
    if q.data == "accounts":
        with connect() as c:
            rows = c.execute("SELECT id,label FROM accounts ORDER BY id").fetchall()
        body = "👤 Account Registry\n" + ("\n".join(f"#{r['id']} — {r['label']}" for r in rows) if rows else "စာရင်းမရှိသေးပါ။")
        await q.edit_message_text(body, reply_markup=menu())
    elif q.data == "requests":
        with connect() as c:
            rows = c.execute("SELECT id,link,status FROM link_requests ORDER BY id DESC LIMIT 10").fetchall()
        body = "🔗 Link Requests\n" + ("\n".join(f"#{r['id']} [{r['status']}] {r['link']}" for r in rows) if rows else "Request မရှိသေးပါ။")
        await q.edit_message_text(body, reply_markup=menu())
    elif q.data == "stats":
        with connect() as c:
            ac = c.execute("SELECT COUNT(*) n FROM accounts").fetchone()["n"]
            pending = c.execute("SELECT COUNT(*) n FROM link_requests WHERE status='pending'").fetchone()["n"]
        await q.edit_message_text(f"📊 Dashboard\nAccount Labels: {ac}\nPending Requests: {pending}", reply_markup=menu())
    elif q.data == "add_help":
        await q.edit_message_text("Account Label ထည့်ရန်:\n/addaccount MyAccount-01", reply_markup=menu())
    else:
        await q.edit_message_text("Commands အတွက် /help ကိုကြည့်ပါ။", reply_markup=menu())


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if await guard(update):
        await update.effective_message.reply_text("ပယ်ဖျက်ပြီးပါပြီ။")


def main():
    if not TOKEN:
        raise SystemExit("BOT_TOKEN environment variable မသတ်မှတ်ရသေးပါ။")
    if not OWNER_ID:
        raise SystemExit("OWNER_ID environment variable မသတ်မှတ်ရသေးပါ။")
    init_db()
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("addaccount", add_account))
    app.add_handler(CommandHandler("accounts", accounts_cmd))
    app.add_handler(CommandHandler("removeaccount", remove_account))
    app.add_handler(CommandHandler("requests", requests_cmd))
    app.add_handler(CommandHandler("close", close_request))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    log.info("KOAP VC Manager is starting")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
