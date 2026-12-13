"""Build docs/FinFinder_Overview.pdf: a 16:9 slide-style deck describing the idea and architecture.

Usage:  python scripts/make_overview_pdf.py      (needs: pip install reportlab)
"""
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "FinFinder_Overview.pdf"

W, H = 960, 540  # 16:9 in points
NAVY = colors.HexColor("#1F3A5F")
RED = colors.HexColor("#C8102E")
TEAL = colors.HexColor("#2A7F78")
GOLD = colors.HexColor("#B7791F")
INK = colors.HexColor("#1E2430")
MUTED = colors.HexColor("#5B6576")
LINE = colors.HexColor("#C9D1DC")
PALE = colors.HexColor("#F3F5F8")
PALE_NAVY = colors.HexColor("#E6ECF4")
PALE_TEAL = colors.HexColor("#E3F1EF")
PALE_RED = colors.HexColor("#FBE9EC")
PALE_GOLD = colors.HexColor("#FBF1E1")

BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=13, leading=18, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=11, leading=15)
TINY = ParagraphStyle("tiny", parent=BODY, fontSize=9.5, leading=12.5, textColor=MUTED)
BOX = ParagraphStyle("box", parent=BODY, fontSize=11, leading=14, alignment=TA_CENTER)

TOTAL = 10


def para(c, text, x, y_top, width, style=BODY):
    """Draw wrapped text with its top at y_top; return the y of its bottom."""
    p = Paragraph(text, style)
    _, h = p.wrap(width, 1000)
    p.drawOn(c, x, y_top - h)
    return y_top - h


def bullets(c, items, x, y_top, width, style=BODY, gap=8, color=RED):
    y = y_top
    for it in items:
        c.setFillColor(color)
        c.circle(x + 4, y - style.leading / 2 - 1, 3, stroke=0, fill=1)
        y = para(c, it, x + 16, y, width - 16, style) - gap
    return y


def header(c, n, title, kicker=""):
    c.setFillColor(colors.white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(RED)
    c.rect(48, H - 58, 6, 30, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.setFont("Helvetica-Bold", 26)
    c.drawString(64, H - 52, title)
    if kicker:
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 13)
        c.drawString(64, H - 74, kicker)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.6)
    c.line(48, 34, W - 48, 34)
    c.setFillColor(MUTED)
    c.setFont("Helvetica", 9)
    c.drawString(48, 20, "FinFinder  |  Canadian banking offer finder  |  MVP design, December 2026")
    c.drawRightString(W - 48, 20, f"{n} / {TOTAL}")


def box(c, x, y, w, h, title, sub="", fill=PALE_NAVY, stroke=NAVY, title_color=NAVY):
    c.setFillColor(fill)
    c.setStrokeColor(stroke)
    c.setLineWidth(1.2)
    c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
    c.setFillColor(title_color)
    c.setFont("Helvetica-Bold", 12.5)
    ty = y + h / 2 + (6 if sub else -4)
    c.drawCentredString(x + w / 2, ty, title)
    if sub:
        para(c, sub, x + 8, ty - 6, w - 16, ParagraphStyle("bs", parent=BOX, fontSize=9.5, leading=12, textColor=MUTED))


def arrow(c, x1, y1, x2, y2, color=MUTED, both=False, width=1.4, label="", label_dx=0, label_dy=6):
    import math
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(width)
    c.line(x1, y1, x2, y2)
    ang = math.atan2(y2 - y1, x2 - x1)

    def head(x, y, a):
        s = 8
        p = c.beginPath()
        p.moveTo(x, y)
        p.lineTo(x - s * math.cos(a - 0.4), y - s * math.sin(a - 0.4))
        p.lineTo(x - s * math.cos(a + 0.4), y - s * math.sin(a + 0.4))
        p.close()
        c.drawPath(p, stroke=0, fill=1)

    head(x2, y2, ang)
    if both:
        head(x1, y1, ang + math.pi)
    if label:
        c.setFont("Helvetica-Oblique", 9)
        c.setFillColor(MUTED)
        c.drawCentredString((x1 + x2) / 2 + label_dx, (y1 + y2) / 2 + label_dy, label)


def card(c, x, y, w, h, title, body, accent=NAVY, fill=PALE, style=BODY):
    c.setFillColor(fill)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.roundRect(x, y, w, h, 8, stroke=1, fill=1)
    c.setFillColor(accent)
    c.rect(x, y + h - 5, w, 5, stroke=0, fill=1)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(x + 14, y + h - 30, title)
    if isinstance(body, list):
        bullets(c, body, x + 14, y + h - 44, w - 28, style, gap=7, color=accent)
    else:
        para(c, body, x + 14, y + h - 40, w - 28, style)


# ------------------------------------------------------------------ slides
def s_title(c):
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(RED)
    c.rect(0, 0, 18, H, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 54)
    c.drawString(80, 320, "FinFinder")
    c.setFont("Helvetica", 22)
    c.setFillColor(colors.HexColor("#DCE4EE"))
    c.drawString(80, 280, "Find where to open your chequing, savings and investing accounts in Canada")
    c.setStrokeColor(RED)
    c.setLineWidth(3)
    c.line(80, 258, 200, 258)
    para(c, "A chat assistant that learns how you bank, then matches you to the best current offers, "
            "with every number traced to its source.",
         80, 240, 640, ParagraphStyle("t", parent=BODY, fontSize=15, leading=21, textColor=colors.HexColor("#C5D0DE")))
    c.setFont("Helvetica", 11)
    c.setFillColor(colors.HexColor("#9FB0C6"))
    c.drawString(80, 70, "Product and architecture overview  |  MVP design  |  December 2026")


def s_problem(c):
    header(c, 2, "The problem and the idea", "Canadians leave money on the table because comparing banks is hard")
    card(c, 48, 130, 420, 290, "The problem", [
        "Dozens of banks, online banks, fintechs and brokerages, each with changing promos.",
        "Bonuses hide conditions: direct deposit, minimum balances, new-clients-only, expiry dates.",
        "Comparison sites list offers, but don't tell <b>you</b> which combination fits your situation.",
        "Most people stay with their Big 6 bank and pay fees while earning little interest.",
    ], accent=RED, fill=PALE_RED)
    card(c, 492, 130, 420, 290, "The idea", [
        "A short conversation (6 to 8 questions) builds a profile of how you bank.",
        "A rules engine scores every eligible product and offer on its <b>12-month dollar value</b>.",
        "It recommends a bundle: where to put chequing, savings and investing, with reasons.",
        "Every rate, fee and bonus is quoted with its source and \"as of\" date.",
        "Information and comparison only: no account access, no stock picking.",
    ], accent=TEAL, fill=PALE_TEAL)


def s_users(c):
    header(c, 3, "Who it's for: three banking styles", "Same engine, different priorities. Style is inferred in conversation, then confirmed.")
    cards = [
        ("Rate chaser", RED, PALE_RED, "\"I don't mind moving money for a better deal.\"",
         ["Maximises 12-month dollar value", "Multiple institutions allowed", "Promos and cash bonuses weigh fully",
          "Flags promo end dates and a 'next move' reminder"]),
        ("Free banking", TEAL, PALE_TEAL, "\"No fees, keep it simple.\"",
         ["$0 monthly fee is a hard filter (or a waiver already met)", "Prefers ongoing rates over short promos",
          "Moderate penalty for each condition to meet"]),
        ("All-in-one", NAVY, PALE_NAVY, "\"Everything in one place, one app.\"",
         ["Whole bundle at one bank group", "Branch access weighted when asked", "Highest penalty for extra hassle"]),
    ]
    x = 48
    for title, acc, fill, quote, items in cards:
        c.setFillColor(fill)
        c.setStrokeColor(LINE)
        c.roundRect(x, 160, 280, 270, 8, stroke=1, fill=1)
        c.setFillColor(acc)
        c.rect(x, 425, 280, 5, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 17)
        c.drawString(x + 16, 398, title)
        y = para(c, f"<i>{quote}</i>", x + 16, 388, 248, ParagraphStyle("q", parent=SMALL, textColor=MUTED))
        bullets(c, items, x + 16, y - 12, 248, BODY, gap=7, color=acc)
        x += 296
    c.setFillColor(PALE_GOLD)
    c.setStrokeColor(GOLD)
    c.roundRect(48, 70, 864, 66, 8, stroke=1, fill=1)
    para(c, "<b>Overlays on any style:</b>  newcomer (under 5 years)  |  student  |  senior  |  Quebec resident.  "
            "These change <b>eligibility</b> (special packages, provincial availability), not preference.",
         64, 122, 832, BODY)


def s_journey(c):
    header(c, 4, "How a conversation works", "The LLM talks; the engine decides")
    steps = [
        ("1. Greet", "What FinFinder is and isn't; consent", PALE),
        ("2. Profile", "6 required answers, 1-2 questions at a time", PALE_NAVY),
        ("3. Confirm", "Client approves a plain-language summary", PALE_NAVY),
        ("4. Search", "Drop ineligible products and offers", PALE_TEAL),
        ("5. Score", "12-month value for each option", PALE_TEAL),
        ("6. Bundle", "Best combination for the style", PALE_TEAL),
        ("7. Explain", "Why, value, conditions, end dates, sources", PALE_RED),
    ]
    bw, bh, gap = 112, 96, 13
    x0, y0 = 48, 300
    for i, (t, s, fill) in enumerate(steps):
        x = x0 + i * (bw + gap)
        box(c, x, y0, bw, bh, t, s, fill=fill, stroke=LINE)
        if i < len(steps) - 1:
            arrow(c, x + bw + 1, y0 + bh / 2, x + bw + gap - 1, y0 + bh / 2)
    # what-if loop: from Explain back to Score
    xe = x0 + 6 * (bw + gap) + bw / 2
    xs = x0 + 4 * (bw + gap) + bw / 2
    c.setStrokeColor(RED)
    c.setLineWidth(1.4)
    c.line(xe, y0, xe, y0 - 34)
    c.line(xe, y0 - 34, xs, y0 - 34)
    arrow(c, xs, y0 - 34, xs, y0 - 1, color=RED)
    c.setFont("Helvetica-Oblique", 10.5)
    c.setFillColor(RED)
    c.drawCentredString((xe + xs) / 2, y0 - 50, "What if... ?  (\"What if I could move my pay?\")  -> update profile, rescore")
    # legend
    lx = 48
    for label, fill in [("Conversation (LLM)", PALE_NAVY), ("Deterministic engine", PALE_TEAL), ("Answer to client", PALE_RED)]:
        c.setFillColor(fill)
        c.setStrokeColor(LINE)
        c.rect(lx, 430, 14, 14, stroke=1, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica", 11)
        c.drawString(lx + 20, 433, label)
        lx += 190
    card(c, 48, 60, 420, 160, "Required profile answers", [
        "Province  |  banking style",
        "Typical chequing balance  |  savings to place",
        "Can you move a direct deposit (your pay)?",
        "Which banks have you used recently? (for new-client offers)",
    ], accent=NAVY)
    card(c, 492, 60, 420, 160, "Never collected", [
        "SIN, account or card numbers, passwords, PINs, logins",
        "The profile tool refuses these keys outright",
        "Income and assets only as optional bands",
    ], accent=RED, fill=PALE_RED)


def s_architecture(c):
    header(c, 5, "Architecture", "Small, testable pieces; the language model never computes money")
    box(c, 48, 230, 130, 70, "Client", "web browser", fill=PALE, stroke=LINE, title_color=INK)
    box(c, 218, 230, 150, 70, "Chat UI", "Streamlit (MVP), Next.js later")
    box(c, 410, 215, 180, 100, "Agent service", "Python tool-calling loop, system prompt, guardrails")
    box(c, 410, 360, 180, 60, "LLM provider", "Claude via API (swappable)", fill=PALE_GOLD, stroke=GOLD, title_color=GOLD)
    box(c, 640, 230, 130, 70, "Tools", "7 JSON-Schema tools", fill=PALE_TEAL, stroke=TEAL, title_color=TEAL)
    box(c, 800, 330, 120, 80, "Scoring engine", "eligibility, 12-month value, bundling", fill=PALE_TEAL, stroke=TEAL, title_color=TEAL)
    box(c, 800, 170, 120, 80, "Offer catalog", "SQLite, Postgres later", fill=PALE_TEAL, stroke=TEAL, title_color=TEAL)
    box(c, 800, 50, 120, 70, "Offer admin", "curate, verify, refresh", fill=PALE_RED, stroke=RED, title_color=RED)
    box(c, 410, 70, 180, 70, "Session store", "profiles, recommendations, audit trail", fill=PALE, stroke=LINE, title_color=INK)

    arrow(c, 179, 265, 217, 265, both=True)
    arrow(c, 369, 265, 409, 265, both=True)
    arrow(c, 500, 316, 500, 359, both=True, color=GOLD, label="messages + tool calls", label_dx=58, label_dy=-3)
    arrow(c, 591, 265, 639, 265, both=True, color=TEAL)
    arrow(c, 771, 280, 799, 350, color=TEAL)
    arrow(c, 771, 250, 799, 220, color=TEAL)
    arrow(c, 860, 251, 860, 329, both=True, color=TEAL)
    arrow(c, 860, 121, 860, 169, color=RED, label="publish after review", label_dx=-62, label_dy=-4)
    arrow(c, 500, 214, 500, 141)

    notes = [
        ("<b>Core rule:</b> every rate, fee, bonus or date in a reply must come from a tool result carrying "
         "an offer ID, source URL and \"as of\" date."),
        ("<b>Provider-neutral:</b> tool specs are plain JSON Schema, so the model can be swapped."),
        ("<b>Human in the loop:</b> offer changes are reviewed before they reach clients."),
    ]
    bullets(c, notes, 48, 200, 330, SMALL, gap=6, color=NAVY)


def s_engine(c):
    header(c, 6, "The scoring engine", "Deterministic Python: same inputs, same answer, fully explainable")
    c.setFillColor(PALE_NAVY)
    c.setStrokeColor(NAVY)
    c.roundRect(48, 360, 864, 76, 8, stroke=1, fill=1)
    c.setFillColor(NAVY)
    c.setFont("Courier-Bold", 15)
    c.drawString(70, 408, "value_12m = promo interest + regular interest + bonuses you can actually get")
    c.drawString(70, 384, "          + cashback - fees not waived - membership fees")
    c.setFont("Helvetica", 11)
    c.setFillColor(MUTED)
    c.drawString(70, 366, "Ranking score = value_12m with style weights, minus an effort penalty per condition and per extra institution")
    card(c, 48, 90, 278, 250, "1. Eligibility", [
        "Province served?", "Newcomer / student only?", "Already a client? (new-client offers drop)",
        "Offer expired or not started?", "Free banking: fee you wouldn't waive?",
    ], accent=NAVY)
    card(c, 341, 90, 278, 250, "2. Feasibility and value", [
        "Each bonus condition is tested against the profile: direct deposit, minimum balance, linked account",
        "Infeasible bonus = $0, shown as \"you could unlock...\"",
        "Tiered rates, promo caps and fee waivers applied",
    ], accent=TEAL, fill=PALE_TEAL)
    card(c, 634, 90, 278, 250, "3. Bundling", [
        "Roles: chequing, emergency savings, investing",
        "Tries combinations within the institution limit",
        "Returns: best fit for style, highest dollar value, simplest setup",
        "Warnings: unverified offer, ending soon, stale data, CDIC limit",
    ], accent=RED, fill=PALE_RED)


def s_results(c):
    header(c, 7, "Example output from the engine", "Three sample clients, offer data as of 2026-12-05 (unverified, for illustration)")
    rows = [
        ("Maya", "Rate chaser, Ontario", "$3k chequing, $25k savings, $10k to invest, can move pay",
         "BMO chequing (+$700 bonus), Oaken savings, Qtrade investing (5% cashback)", "$1,785"),
        ("Sam", "Free banking, BC, newcomer", "$1.5k chequing, $6k savings, can move pay",
         "Simplii No Fee Chequing (+$350 bonus), Oaken savings", "$518"),
        ("Lin", "All-in-one, Quebec, wants a branch", "$5k chequing, $15k savings, already at RBC",
         "BMO Performance Chequing (+$700) and BMO Savings Amplifier promo", "$992"),
    ]
    cols = [(48, 80, "Client"), (128, 160, "Style"), (288, 220, "Situation"), (508, 286, "Recommended bundle"), (794, 118, "12-month value")]
    y = 404
    c.setFillColor(NAVY)
    c.rect(48, y - 6, 864, 30, stroke=0, fill=1)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 12)
    for x, w, t in cols:
        c.drawString(x + 10, y + 4, t)
    y -= 6
    for i, r in enumerate(rows):
        rh = 72
        c.setFillColor(PALE if i % 2 == 0 else colors.white)
        c.rect(48, y - rh, 864, rh, stroke=0, fill=1)
        for (x, w, _), val in zip(cols, r):
            st = ParagraphStyle("cell", parent=SMALL)
            if val.startswith("$") and len(val) < 8:
                st = ParagraphStyle("money", parent=BODY, fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=TEAL)
            elif x == 48:
                st = ParagraphStyle("name", parent=BODY, fontName="Helvetica-Bold")
            para(c, val, x + 10, y - 14, w - 20, st)
        y -= rh
    para(c, "Each line item also carries its breakdown (interest, bonus, fees, effort), the conditions to meet, "
            "the offer end date, deposit protection (CDIC / CIPF) and the source link. The chat explains this in plain words.",
         48, 150, 864, ParagraphStyle("n", parent=BODY, textColor=MUTED))


def s_data(c):
    header(c, 8, "Data model and offer catalog", "Durable products vs. time-boxed offers, with structured conditions")
    # ER mini diagram
    box(c, 48, 360, 150, 60, "Institution", "type, protection, provinces")
    box(c, 248, 360, 150, 60, "Product", "fees, rate tiers, eligibility")
    box(c, 448, 360, 150, 60, "Offer", "promo / bonus, dates, source", fill=PALE_RED, stroke=RED, title_color=RED)
    box(c, 648, 360, 150, 60, "Offer condition", "direct deposit, min balance...", fill=PALE_RED, stroke=RED, title_color=RED)
    for x in (199, 399, 599):
        arrow(c, x, 390, x + 48, 390, label="1 : many", label_dy=6)
    box(c, 248, 250, 150, 60, "Client profile", "built from chat", fill=PALE_GOLD, stroke=GOLD, title_color=GOLD)
    box(c, 448, 250, 150, 60, "Recommendation", "bundles + items, engine version", fill=PALE_GOLD, stroke=GOLD, title_color=GOLD)
    arrow(c, 399, 280, 447, 280)
    arrow(c, 523, 311, 523, 359, label="uses", label_dx=16, label_dy=0)
    card(c, 48, 60, 420, 170, "Seed catalog today", [
        "17 institutions: Big 6, online banks, fintechs, brokerages",
        "19 products, 13 live offers, collected 2026-12-05",
        "From comparison sites: <b>every offer must be verified on the bank's own site</b> before real use",
    ], accent=NAVY)
    card(c, 492, 60, 420, 170, "Keeping it fresh", [
        "Weekly promo refresh, monthly product refresh",
        "Offers auto-expire when their end date passes",
        "Stale data (> 14 days) is flagged in answers",
        "Phase 2: a refresh agent diffs source pages and queues changes for human approval",
    ], accent=TEAL, fill=PALE_TEAL)


def s_trust(c):
    header(c, 9, "Trust and compliance (Canada)", "Points to check before launch; not legal advice")
    items = [
        ("Positioning", "Comparison and education. Recommends <b>where to open accounts</b>, never specific securities. "
                        "Advice on securities would bring provincial registration (CSA members).", NAVY, PALE_NAVY),
        ("Privacy", "PIPEDA, plus Quebec Law 25 for Quebec residents: purpose statement, consent, data minimisation, "
                    "retention limit, delete on request.", TEAL, PALE_TEAL),
        ("Accuracy", "Every offer shown with source link and \"as of\" date. Unverified or ending-soon offers flagged. "
                     "\"Confirm with the institution\" on every answer.", RED, PALE_RED),
        ("Protection", "Shows CDIC, provincial insurer or CIPF for every account. Warns above CDIC's $100,000 "
                       "per-category limit.", GOLD, PALE_GOLD),
        ("Disclosure", "If referral revenue is added, disclose it in the UI and keep ranking independent of payouts (logged).",
         MUTED, PALE),
    ]
    y = 440
    for t, body, acc, fill in items:
        c.setFillColor(fill)
        c.setStrokeColor(LINE)
        c.roundRect(48, y - 64, 864, 64, 8, stroke=1, fill=1)
        c.setFillColor(acc)
        c.rect(48, y - 64, 6, 64, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(68, y - 37, t)
        _, bh = Paragraph(body, BODY).wrap(700, 1000)
        para(c, body, 190, y - 32 + bh / 2, 700, BODY)
        y -= 76


def s_roadmap(c):
    header(c, 10, "Roadmap and open decisions", "4-week MVP, then grow the catalog and product lines")
    weeks = [
        ("Week 1", "Verify seed offers; engine unit tests on 6 sample profiles"),
        ("Week 2", "Agent loop with tool calling; Streamlit chat; profile questions"),
        ("Week 3", "Bundles and explanations; what-if; save and export recommendations"),
        ("Week 4", "10-15 user tests per style; tune weights and questions; offer refresh routine"),
    ]
    x = 48
    c.setStrokeColor(NAVY)
    c.setLineWidth(3)
    c.line(60, 400, 900, 400)
    for i, (wk, txt) in enumerate(weeks):
        cx = x + 12 + i * 216
        c.setFillColor(RED if i == 0 else NAVY)
        c.circle(cx, 400, 9, stroke=0, fill=1)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(cx - 10, 420, wk)
        para(c, txt, cx - 10, 380, 196, SMALL)
    c.setFont("Helvetica-Bold", 10)
    c.setFillColor(TEAL)
    c.drawString(48, 300, "STATUS TODAY: design, data model, engine, agent and chat UI are built; offers are not yet verified; no tests yet.")
    card(c, 48, 80, 420, 190, "Open decisions", [
        "LLM provider and model (specs already portable)",
        "Business model: referral fees vs. subscription",
        "Add credit cards in v1.1? (high demand, more data work)",
        "French language support (needed for Quebec)",
    ], accent=RED, fill=PALE_RED)
    card(c, 492, 80, 420, 190, "Later phases", [
        "Credit cards, GICs, mortgages, loans",
        "Automated offer refresh with human approval",
        "Optional Open Banking connection for real balances",
        "Reminders when a promo rate ends (\"time to move\")",
    ], accent=TEAL, fill=PALE_TEAL)


def main():
    c = canvas.Canvas(str(OUT), pagesize=(W, H))
    c.setTitle("FinFinder: product and architecture overview")
    c.setAuthor("FinFinder")
    for s in (s_title, s_problem, s_users, s_journey, s_architecture, s_engine, s_results, s_data, s_trust, s_roadmap):
        s(c)
        c.showPage()
    c.save()
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
