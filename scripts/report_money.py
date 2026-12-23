"""Paper simulation of investing 10,000 EGP on each test's forecasts, as an Arabic HTML report.

Usage: python report_money.py

Rule: buy at the open on an "up" forecast, keep holding on "up" or "flat",
sell at the open on "down", sell what is left at the last close. FEE is assumed.
"""
import csv

import run_exam as exam

START_MONEY, FEE = 10_000, 0.0025
RESULTS = exam.ROOT / "results"
OUT = RESULTS / "report_money.html"
EARLIER = {
    "7ed2f6df": "قواعد البداية (من غير تعلم)",
    "35ffccbe": "تعلم بالدفعات على 80 جلسة",
    "e67e79fb": "تعلم بالدفعات على 100 جلسة",
    "e01d86a7": "قواعد البداية + أرقام",
    "2f76d31c": "تعلم بالدفعات + أرقام",
}


def read(path):
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def simulate(prices, opens, ids, calls):
    """Portfolio value after each close, and how many buys and sells happened."""
    cash, units, trades, values = START_MONEY, 0.0, 0, []
    for n, (i, call) in enumerate(zip(ids, calls)):
        want = call == "up" or (units > 0 and call == "flat")
        if want and not units:
            units, cash, trades = cash * (1 - FEE) / opens[i], 0, trades + 1
        elif not want and units:
            cash, units, trades = units * opens[i] * (1 - FEE), 0.0, trades + 1
        if n == len(ids) - 1 and units:
            cash, units, trades = units * prices.close[i] * (1 - FEE), 0.0, trades + 1
        values.append(cash + units * prices.close[i])
    return values, trades


def worst_drop(values):
    peak, worst = START_MONEY, 0.0
    for value in values:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1)
    return worst


def measure(prices, opens, index, rows):
    rows = sorted(rows, key=lambda r: r["session"])
    ids = [index[r["session"]] for r in rows]
    student, trades = simulate(prices, opens, ids, [r["day"] for r in rows])
    hold, _ = simulate(prices, opens, ids, ["up"] * len(ids))
    right = sum(r["day"] == exam.label(prices.close[i] / prices.close[i - 1] - 1, exam.FLAT_DAY)
                for r, i in zip(rows, ids))
    return {"dates": [r["session"] for r in rows], "student": student, "hold": hold,
            "trades": trades, "right": right, "n": len(rows)}


def money(value):
    return f"{value:,.0f}"


def chart(result):
    width, height, left, top, bottom = 720, 280, 60, 12, 28
    values = result["student"] + result["hold"] + [START_MONEY]
    low, high = min(values) - 100, max(values) + 100
    n = result["n"]

    def x(k):
        return left + k * (width - left - 12) / max(n - 1, 1)

    def y(v):
        return top + (high - v) * (height - top - bottom) / (high - low)

    out = [f'<svg viewBox="0 0 {width} {height}" dir="ltr" role="img" '
           'aria-label="قيمة المبلغ يوم بيوم">']
    for k in range(5):
        value = low + k * (high - low) / 4
        out.append(f'<line class="grid" x1="{left}" x2="{width - 12}" y1="{y(value):.1f}" '
                   f'y2="{y(value):.1f}"/><text x="{left - 8}" y="{y(value) + 4:.1f}" '
                   f'text-anchor="end">{money(value)}</text>')
    out.append(f'<line class="base" x1="{left}" x2="{width - 12}" y1="{y(START_MONEY):.1f}" '
               f'y2="{y(START_MONEY):.1f}"/>')
    for key, css in (("hold", "s2"), ("student", "s1")):
        points = " ".join(f"{x(k):.1f},{y(v):.1f}" for k, v in enumerate(result[key]))
        out.append(f'<polyline class="{css}" points="{points}"/>')
    step = (width - left - 12) / max(n - 1, 1)
    for k, date in enumerate(result["dates"]):
        out.append(f'<rect class="hit" x="{x(k) - step / 2:.1f}" y="{top}" width="{step:.1f}" '
                   f'height="{height - top - bottom}"><title>{date}\nالطالب: '
                   f'{money(result["student"][k])}\nشراء وانتظار: {money(result["hold"][k])}'
                   '</title></rect>')
    for k in (0, n // 2, n - 1):
        anchor = "start" if k == 0 else "end" if k == n - 1 else "middle"
        out.append(f'<text x="{x(k):.1f}" y="{height - 8}" text-anchor="{anchor}">'
                   f'{result["dates"][k]}</text>')
    return "".join(out) + "</svg>"


def section(title, note, result):
    final, hold = result["student"][-1], result["hold"][-1]
    days = "".join(f"<tr><td>{d}</td><td>{money(s)}</td><td>{money(h)}</td></tr>"
                   for d, s, h in zip(result["dates"], result["student"], result["hold"]))
    return f"""<section><h2>{title}</h2><p>{note}. {result['n']} جلسة،
من {result['dates'][0]} إلى {result['dates'][-1]}.</p>
<div class="tiles">
<div><span>باتباع الطالب</span><b>{money(final)} ج</b><em>{final - START_MONEY:+,.0f} ج</em></div>
<div><span>شراء أول يوم والانتظار</span><b>{money(hold)} ج</b><em>{hold - START_MONEY:+,.0f} ج</em></div>
<div><span>اتجاه اليوم صح</span><b>{result['right']} من {result['n']}</b></div>
<div><span>عمليات بيع وشرا</span><b>{result['trades']}</b></div>
<div><span>أكبر نزول من أعلى قيمة</span><b dir="ltr">{worst_drop(result['student']):.1%}</b></div>
</div>
<p class="legend"><i class="k1"></i> باتباع الطالب <i class="k2"></i> شراء وانتظار</p>
{chart(result)}
<details><summary>قيمة فلوسك آخر كل يوم</summary><p>الرقم هو قيمة كل الفلوس (الكاش والأسهم) بسعر إغلاق اليوم، مش الباقي بعد الشرا.</p><table><tr><th>الجلسة</th><th>الطالب</th>
<th>شراء وانتظار</th></tr>{days}</table></details></section>"""


STYLE = """
:root{--bg:#fcfcfb;--ink:#0b0b0b;--soft:#52514e;--line:#e4e3df;--s1:#2a78d6;--s2:#eb6834}
@media (prefers-color-scheme:dark){:root{--bg:#1a1a19;--ink:#fff;--soft:#c3c2b7;
--line:#383835;--s1:#3987e5;--s2:#d95926}}
body{background:var(--bg);color:var(--ink);font:16px/1.7 system-ui,sans-serif;max-width:780px;
margin:auto;padding:24px 16px}
.tiles{display:flex;flex-wrap:wrap;gap:8px}
.tiles div{border:1px solid var(--line);border-radius:8px;padding:8px 14px;flex:1;min-width:130px}
.tiles span,.tiles em{display:block;color:var(--soft);font-size:13px;font-style:normal}
.tiles b{font-size:21px}
svg{width:100%;height:auto} svg text{fill:var(--soft);font-size:11px}
.grid{stroke:var(--line)} .base{stroke:var(--soft);stroke-dasharray:4 4}
polyline{fill:none;stroke-width:2} .s1{stroke:var(--s1)} .s2{stroke:var(--s2);stroke-dasharray:7 4}
.hit{fill:transparent} .hit:hover{fill:var(--line);opacity:.35}
.legend i{display:inline-block;width:18px;height:3px;vertical-align:middle;margin-inline-start:12px}
.k1{background:var(--s1)} .k2{background:var(--s2)}
table{border-collapse:collapse;width:100%} td,th{border-bottom:1px solid var(--line);
padding:4px 8px;text-align:right}
"""


def main():
    prices = exam.load_prices()
    opens = prices["Open"].astype(str).str.replace(",", "").astype(float)
    index = {str(d.date()): i for i, d in enumerate(prices.date)}
    parts = []
    for title, note, name in (
        ("المقالات الكاملة", "الطالب بيبحث، والمعلم بيفلتر، وبيتعلم يوم بيوم", "daily_full.csv"),
        ("عناوين الأخبار", "بيتعلم يوم بيوم من العناوين", "daily.csv"),
    ):
        parts.append(section(title, note, measure(prices, opens, index, read(RESULTS / name))))
    table = []
    predictions = read(RESULTS / "predictions.csv")
    for rules, title in EARLIER.items():
        rows = [r for r in predictions if r["rules"] == rules]
        r = measure(prices, opens, index, rows)
        table.append(f"<tr><td>{title}</td><td>{money(r['student'][-1])}</td>"
                     f"<td>{money(r['hold'][-1])}</td><td>{r['right']} من {r['n']}</td>"
                     f"<td>{r['trades']}</td></tr>")
    OUT.write_text(f"""<!DOCTYPE html><html lang="ar" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>تقرير استثمار 10,000 جنيه</title><style>{STYLE}</style></head><body>
<h1>لو استثمرت 10,000 جنيه على توقعات الطالب</h1>
<p><b>محاكاة على الماضي، مش فلوس حقيقية ولا نصيحة استثمار.</b> يشتري عند الافتتاح لما الطالب
يقول صعود، ويفضل ماسك على صعود أو عرضي، ويبيع عند الافتتاح على هبوط، ويبيع الباقي آخر يوم.
العمولة مفترضة {FEE:.2%} على كل عملية.</p>
{''.join(parts)}
<section><h2>الاختبارات الأقدم (بنفس القاعدة)</h2><table><tr><th>الاختبار</th>
<th>باتباع الطالب</th><th>شراء وانتظار</th><th>اتجاه صح</th><th>عمليات</th></tr>
{''.join(table)}</table></section>
<section><h2>قبل ما تعتمد على الأرقام</h2><ul>
<li>الفترة قصيرة (أقل من شهرين)، والفروق ممكن تكون حظ.</li>
<li>جربنا طرق كتير على نفس الفترة، فأحسن رقم فيهم غالباً متفائل.</li>
<li>قاعدة البيع والشرا اتحطت بعد ما التوقعات بدأت. قاعدة تانية تطلع رقم تاني.</li>
<li>المؤشر نفسه ما بيتشريش. محتاج صندوق يتبعه، وأداؤه وعمولته ممكن يختلفوا.</li>
<li>الحكم الأخير اختبار لايف على الورق.</li></ul></section></body></html>""", encoding="utf-8")
    print(OUT)


if __name__ == "__main__":
    main()
