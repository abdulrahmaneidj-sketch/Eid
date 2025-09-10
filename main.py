import os, json, random, logging
from pathlib import Path
from aiogram import Bot, Dispatcher, types, executor
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise SystemExit("BOT_TOKEN required")

BASE_DIR = Path(__file__).parent
with open(BASE_DIR/"cases.json","r",encoding="utf-8") as f:
    CASES = json.load(f)
with open(BASE_DIR/"tests.json","r",encoding="utf-8") as f:
    TESTS = json.load(f)
with open(BASE_DIR/"sections.json","r",encoding="utf-8") as f:
    SECTIONS = json.load(f)

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(bot)

def main_menu_kb():
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton("📚 التعليم", callback_data="sec_education"))
    kb.add(InlineKeyboardButton("🩺 الحالات", callback_data="sec_cases"))
    kb.add(InlineKeyboardButton("📝 الاختبارات", callback_data="sec_tests"))
    kb.add(InlineKeyboardButton("❓ الأسئلة الشائعة", callback_data="sec_faq"))
    kb.add(InlineKeyboardButton("📝 الملاحظات", callback_data="sec_notes"))
    kb.add(InlineKeyboardButton("🖼️ الصور", callback_data="sec_images"))
    kb.add(InlineKeyboardButton("📚 المصادر", callback_data="sec_sources"))
    return kb

@dp.message_handler(commands=["start","help"])
async def cmd_start(message: types.Message):
    await message.answer("أهلًا بك في *ECG with Abu Eid* 👋\nاختر من القائمة:", reply_markup=main_menu_kb(), parse_mode="Markdown")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("sec_"))
async def section_handler(q: types.CallbackQuery):
    key = q.data.split("_",1)[1]
    await q.answer()
    if key == "education":
        text = "*قسم التعليم*\n\n- مقدمة\n- موجات P/QRS/T\n- أمثلة"
        kb = InlineKeyboardMarkup().add(InlineKeyboardButton("⬅️ رجوع", callback_data="back_main"))
        await q.message.edit_text(text, reply_markup=kb, parse_mode="Markdown")
    elif key == "cases":
        await send_cases_list(q, page=0)
    elif key == "tests":
        await send_tests_menu(q)
    elif key == "faq":
        await q.message.edit_text("*الأسئلة الشائعة*\n- سؤال 1\n- سؤال 2", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("⬅️ رجوع", callback_data="back_main")), parse_mode="Markdown")
    elif key == "notes":
        await q.message.edit_text("*الملاحظات*\n- نقطة 1\n- نقطة 2", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("⬅️ رجوع", callback_data="back_main")), parse_mode="Markdown")
    elif key == "images":
        kb = InlineKeyboardMarkup(row_width=1)
        imgs = ["ecg_basics","p_wave","qrs_complex","t_wave","axis","artifacts"]
        for im in imgs:
            kb.add(InlineKeyboardButton(im.replace("_"," ").title(), callback_data=f"img_{im}"))
        kb.add(InlineKeyboardButton("⬅️ رجوع", callback_data="back_main"))
        await q.message.edit_text("اختر صورة:", reply_markup=kb)
    elif key == "sources":
        await q.message.edit_text("*المصادر*\n1. ECG Book", reply_markup=InlineKeyboardMarkup().add(InlineKeyboardButton("⬅️ رجوع", callback_data="back_main")), parse_mode="Markdown")

@dp.callback_query_handler(lambda c: c.data and c.data.startswith("img_"))
async def img_handler(q: types.CallbackQuery):
    name = q.data.split("_",1)[1]
    path = BASE_DIR/"images"/f"{name}.png"
    if path.exists():
        await bot.send_photo(q.from_user.id, photo=open(path,"rb"))
    await q.answer()

async def send_cases_list(q, page=0, per_page=8):
    start = page*per_page
    items = CASES[start:start+per_page]
    kb = InlineKeyboardMarkup(row_width=1)
    for c in items:
        kb.add(InlineKeyboardButton(f\"{c['id']}. {c['title']}\", callback_data=f\"case_{c['id']}\"))
    nav = []
    if start>0:
        nav.append(InlineKeyboardButton(\"⬅️ السابق\", callback_data=f\"cases_page_{page-1}\"))
    if start+per_page < len(CASES):
        nav.append(InlineKeyboardButton(\"التالي ➡️\", callback_data=f\"cases_page_{page+1}\"))
    nav.append(InlineKeyboardButton(\"⬅️ رجوع\", callback_data=\"back_main\"))
    kb.row(*nav)
    await q.message.edit_text(\"اختر الحالة:\", reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data and c.data.startswith(\"cases_page_\"))
async def cases_page(q: types.CallbackQuery):
    page = int(q.data.split(\"_\")[-1])
    await send_cases_list(q, page=page)

@dp.callback_query_handler(lambda c: c.data and c.data.startswith(\"case_\"))
async def case_detail(q: types.CallbackQuery):
    cid = int(q.data.split(\"_\")[-1])
    case = next((x for x in CASES if x[\"id\"]==cid), None)
    if not case:
        await q.answer(\"غير موجود\")
        return
    caption = f\"*{case['title']}*\\n\\n{case.get('short_description','')}\"
    kb = InlineKeyboardMarkup().add(InlineKeyboardButton(\"📝 اختبار لهذه الحالة\", callback_data=f\"quiz_case_{cid}\"))
    kb.add(InlineKeyboardButton(\"⬅️ رجوع للقائمة الحالات\", callback_data=\"sec_cases\"))
    await bot.send_photo(q.from_user.id, photo=open(BASE_DIR/case['image'],\"rb\"), caption=caption, parse_mode=\"Markdown\", reply_markup=kb)
    try:
        await q.message.delete()
    except:
        pass

async def send_tests_menu(q):
    kb = InlineKeyboardMarkup(row_width=1)
    kb.add(InlineKeyboardButton(\"اختبار عشوائي\", callback_data=\"test_random\"))
    kb.add(InlineKeyboardButton(\"اختبار سريع (10 أسئلة)\", callback_data=\"test_quick\"))
    kb.add(InlineKeyboardButton(\"⬅️ رجوع\", callback_data=\"back_main\"))
    await q.message.edit_text(\"اختر نوع الاختبار:\", reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data and c.data.startswith(\"test_\"))
async def test_router(q: types.CallbackQuery):
    key = q.data.split(\"_\")[-1]
    if key == \"random\" or key == \"quick\":
        test = random.choice(TESTS)
        await send_test(q, test)

async def send_test(q, test):
    kb = InlineKeyboardMarkup(row_width=1)
    for idx, opt in enumerate(test.get(\"options\",[])):
        kb.add(InlineKeyboardButton(opt, callback_data=f\"answer_{test['id']}_{idx}\"))
    kb.add(InlineKeyboardButton(\"⬅️ رجوع\", callback_data=\"sec_tests\"))
    caption = f\"*{test['title']}*\\n\\n{test.get('question','')}\"
    try:
        await bot.send_photo(q.from_user.id, photo=open(BASE_DIR/test['image'],\"rb\"), caption=caption, parse_mode=\"Markdown\", reply_markup=kb)
    except:
        await q.message.edit_text(caption, reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data and c.data.startswith(\"quiz_case_\"))
async def quiz_case(q: types.CallbackQuery):
    cid = int(q.data.split(\"_\")[-1])
    case = next((x for x in CASES if x[\"id\"]==cid), None)
    if not case:
        await q.answer(\"غير موجود\")
        return
    qdata = case.get(\"quiz\",{})
    kb = InlineKeyboardMarkup(row_width=1)
    for idx, opt in enumerate(qdata.get(\"options\",[])):
        kb.add(InlineKeyboardButton(opt, callback_data=f\"answer_case_{cid}_{idx}\"))
    kb.add(InlineKeyboardButton(\"⬅️ رجوع للحالة\", callback_data=f\"case_{cid}\"))
    try:
        await bot.send_photo(q.from_user.id, photo=open(BASE_DIR/case['image'],\"rb\"), caption=f\"*سؤال للاختبار:*\\n{qdata.get('question','')}\", parse_mode=\"Markdown\", reply_markup=kb)
    except:
        await q.message.edit_text(qdata.get('question',''), reply_markup=kb)

@dp.callback_query_handler(lambda c: c.data and c.data.startswith(\"answer_\"))
async def answer_handler(q: types.CallbackQuery):
    parts = q.data.split(\"_\")
    if parts[0] == \"answer\" and len(parts)>=3:
        tid = int(parts[1]); idx = int(parts[2])
        test = next((t for t in TESTS if t[\"id\"]==tid), None)
        if test:
            correct = test.get(\"answer_index\",0)
            if idx == correct:
                await q.message.edit_text(\"✅ صحيح!\")
            else:
                await q.message.edit_text(f\"❌ خطأ. الإجابة الصحيحة: {test['options'][correct]}\")
    elif parts[0] == \"answer\" and parts[1] == \"case\":
        cid = int(parts[2]); idx = int(parts[3])
        case = next((c for c in CASES if c[\"id\"]==cid), None)
        if case:
            correct = case.get(\"quiz\",{}).get(\"answer_index\",0)
            if idx == correct:
                await q.message.edit_text(\"✅ صحيح!\")
            else:
                await q.message.edit_text(f\"❌ خطأ. الإجابة الصحيحة: {case.get('quiz',{}).get('options',[])[correct]}\" )
    await q.answer()

@dp.callback_query_handler(lambda c: c.data == \"back_main\")
async def back_main(q: types.CallbackQuery):
    await q.message.edit_text(\"رجعنا للقائمة الرئيسية:\", reply_markup=main_menu_kb())

@dp.message_handler()
async def text_handler(message: types.Message):
    txt = (message.text or \"\").strip()
    if txt.isdigit():
        num = int(txt)
        if 1 <= num <= len(CASES):
            case = next((c for c in CASES if c[\"id\"]==num), None)
            if case:
                qdata = case.get(\"quiz\",{})
                kb = InlineKeyboardMarkup(row_width=1)
                for idx, opt in enumerate(qdata.get(\"options\",[])):
                    kb.add(InlineKeyboardButton(opt, callback_data=f\"answer_case_{num}_{idx}\"))
                kb.add(InlineKeyboardButton(\"⬅️ رجوع\", callback_data=f\"case_{num}\"))
                try:
                    await bot.send_photo(message.chat.id, photo=open(BASE_DIR/case['image'],\"rb\"), caption=f\"*سؤال للاختبار:*\\n{qdata.get('question','')}\", parse_mode=\"Markdown\", reply_markup=kb)
                except:
                    await message.reply(qdata.get('question',''), reply_markup=kb)
        else:
            await message.reply(\"رقم غير صالح.\")
    else:
        await message.reply(\"اكتب /start للرجوع للقائمة أو استخدم الأزرار.\")

if __name__ == \"__main__\":
    executor.start_polling(dp, skip_updates=True)
