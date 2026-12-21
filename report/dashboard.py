"""HTML dashboard for one month. One small file, no libraries, works offline."""
import json
from string import capwords
from html import escape

import pandas as pd

NAMES = {"EIRE": "Ireland"}


def _money(v, sign=False):
    mark = "−" if v < 0 else ("+" if sign else "")
    return f"{mark}£{abs(v):,.0f}"


def _short(v):
    if abs(v) >= 1e6:
        return f"£{v / 1e6:.2f}M"
    return f"£{v / 1e3:,.0f}K" if abs(v) >= 1e4 else _money(v)


def _headline(month, months, variance):
    name = pd.Period(month, "M").strftime("%B")
    if not variance or not variance["start"]:
        return f"{name} in numbers."
    change = variance["end"] / variance["start"] - 1
    verb = "rose" if change >= 0 else "fell"
    up = change >= 0
    reasons = {
        "volume": "customers bought more items" if up else "customers bought fewer items",
        "price": "prices were higher" if up else "prices were lower",
        "mix": "of a shift in the product mix",
        "new": "of new products",
        "lost": "some products stopped selling",
    }
    # only effects that point the same way as the total can explain it
    biggest = max(reasons, key=lambda k: variance[k] * (1 if up else -1))
    return (f"Sales {verb} {abs(change):.1%} in {name}, "
            f"mainly because {reasons[biggest]}.")


def _metric(label, value, now, before, good_when_up=True):
    delta = '<small class="muted">No earlier month</small>'
    if before is not None and not pd.isna(before) and before:
        change = now / before - 1
        css = "good" if (change >= 0) == good_when_up else "bad"
        delta = f'<small class="{css}">{"+" if change >= 0 else "−"}{abs(change):.1%}</small>'
    return f'<div class="metric"><span>{label}</span><strong>{value}</strong>{delta}</div>'


def _ranking(pairs):
    top = max((v for _, v in pairs), default=1)
    return "".join(
        f'<li><div><span>{escape(str(name))}</span><b>{_money(v)}</b></div>'
        f'<i style="width:{v / top:.1%}"></i></li>' for name, v in pairs)


def _effects(variance):
    if not variance:
        return "<p class='muted'>No previous month to compare with.</p>"
    items = [("Volume", "Number of items sold", variance["volume"]),
             ("Price", "Price changes on the same products", variance["price"]),
             ("Mix", "Shift to cheaper or dearer products", variance["mix"]),
             ("New products", "Not sold the month before", variance["new"]),
             ("Lost products", "No longer sold this month", variance["lost"])]
    top = max(abs(v) for *_, v in items) or 1
    rows = "".join(
        f'<div class="effect"><div><b>{n}</b><span>{d}</span></div>'
        f'<div class="track"><i class="{"up" if v >= 0 else "down"}" '
        f'style="width:{abs(v) / top:.1%}"></i></div><em>{_money(v, True)}</em></div>'
        for n, d, v in items)
    total = variance["end"] - variance["start"]
    return (rows + f'<div class="total"><span>{_money(variance["start"])} → '
            f'{_money(variance["end"])}</span><b>{_money(total, True)}</b></div>')


def _order_times(current):
    when = pd.to_datetime(current["InvoiceDate"])
    grid = current.assign(day=when.dt.dayofweek, hour=when.dt.hour).pivot_table(
        index="day", columns="hour", values="Value", aggfunc="sum", fill_value=0)
    top = grid.to_numpy().max() or 1
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    cells = "<span></span>" + "".join(f"<span>{h}</span>" for h in grid.columns)
    for day, row in grid.iterrows():
        cells += f"<span>{days[day]}</span>"
        for hour, v in row.items():
            alpha = 0.05 + 0.95 * (max(v, 0) / top) ** 0.6
            cells += (f'<i title="{days[day]} {hour}:00  {_money(v)}" '
                      f'style="background:rgba(0,113,227,{alpha:.2f})"></i>')
    return (f'<div class="heat" style="grid-template-columns:40px repeat({len(grid.columns)},1fr)">'
            f"{cells}</div>")


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__ · Sales</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f5f5f7;color:#1d1d1f;-webkit-font-smoothing:antialiased;
 font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display",Inter,"Helvetica Neue",sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1080px;margin:auto;padding:64px 24px 48px}
.eyebrow{font-size:17px;font-weight:600;color:#6e6e73;margin:0 0 8px}
h1{font-size:clamp(32px,5vw,52px);line-height:1.08;letter-spacing:-.022em;margin:0;max-width:24ch;text-wrap:balance}
.notes{color:#6e6e73;font-size:17px;line-height:1.5;margin:18px 0 40px}
section{background:#fff;border-radius:22px;padding:32px;margin-bottom:16px;min-width:0}
h2{font-size:24px;letter-spacing:-.015em;margin:0 0 4px}
.sub{margin:0 0 24px;color:#6e6e73;font-size:15px}
.muted,.metric span{color:#6e6e73}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);row-gap:30px}
.metric span,.metric small{display:block;font-size:14px}
.metric strong{display:block;font-size:40px;font-weight:600;letter-spacing:-.025em;margin:4px 0}
.good{color:#1d7f37}.bad{color:#d70015}
.chart{position:relative;height:280px;cursor:crosshair}
.chart svg{position:absolute;inset:0;width:100%;height:100%;overflow:visible}
.grid{position:absolute;left:0;right:0;border-top:1px solid #e8e8ed;font-size:12px;color:#86868b}
.grid span{position:absolute;left:0;bottom:3px}
.axis{display:flex;justify-content:space-between;color:#86868b;font-size:12px;margin-top:10px}
.cursor{position:absolute;top:0;bottom:0;width:1px;background:#d2d2d7;display:none}
.tip{position:absolute;top:-8px;transform:translateX(-50%);white-space:nowrap;background:#1d1d1f;color:#fff;border-radius:10px;padding:7px 11px;font-size:13px;display:none}
.effect{display:grid;grid-template-columns:minmax(0,300px) 1fr 120px;gap:20px;align-items:center;padding:14px 0;border-top:1px solid #e8e8ed}
.effect b{display:block;font-size:17px}.effect span{font-size:13px;color:#6e6e73}
.track{height:8px}.track i{display:block;height:8px;border-radius:8px;min-width:4px}
.up{background:#0071e3}.down{background:#ff453a}
.effect em{font-style:normal;text-align:right;font-size:17px;font-weight:600}
.total{display:flex;justify-content:space-between;border-top:1px solid #1d1d1f;padding-top:16px;font-size:17px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:16px}
ol{list-style:none;margin:0;padding:0}
ol li{padding:11px 0;border-top:1px solid #e8e8ed;font-size:14px}
ol li div{display:flex;justify-content:space-between;gap:12px;margin-bottom:7px}
ol li b{font-weight:600}ol li i{display:block;height:3px;border-radius:3px;background:#0071e3}
.heat{display:grid;gap:4px;align-items:center;font-size:12px;color:#86868b;text-align:center}
.heat i{height:30px;border-radius:6px}
footer{color:#86868b;font-size:12px;line-height:1.6;margin-top:24px}
@media(max-width:760px){.metrics{grid-template-columns:1fr 1fr}.two{grid-template-columns:1fr}
 .effect{grid-template-columns:1fr auto}.track{display:none}.metric strong{font-size:30px}section{padding:22px}}
</style></head><body><main>
<p class="eyebrow">Sales report · __TITLE__</p>
<h1>__HEADLINE__</h1>
<p class="notes">__NOTES__</p>
<section><div class="metrics">__METRICS__</div></section>
<section><h2>Net sales</h2><p class="sub">Monthly. Dashed line: assumed target, last year plus 5 %.</p>
<div class="chart" id="chart"><svg viewBox="0 0 1000 280" preserveAspectRatio="none"></svg><div class="cursor"></div><div class="tip"></div></div>
<div class="axis" id="axis"></div></section>
<section><h2>What changed</h2><p class="sub">Gross sales compared with the month before.</p>__EFFECTS__</section>
<div class="two">
<section><h2>Best sellers</h2><p class="sub">Top products this month.</p><ol>__PRODUCTS__</ol></section>
<section><h2>Abroad</h2><p class="sub">Top countries outside the UK.</p><ol>__COUNTRIES__</ol></section>
</div>
<section><h2>Order times</h2><p class="sub">Darker means more sales. Point at a square for the amount.</p>__TIMES__</section>
<footer>Data: Online Retail II, UCI Machine Learning Repository, CC BY 4.0. A UK online shop, 2009 to 2011.</footer>
</main>
<script>
const d=__DATA__, box=document.getElementById('chart'), svg=box.querySelector('svg');
const top_=Math.max(...d.map(p=>Math.max(p.net,p.target||0)))*1.08, n=d.length;
const x=i=>n>1?i/(n-1)*1000:500, y=v=>280-v/top_*280;
const line=k=>d.map((p,i)=>p[k]==null?null:x(i)+','+y(p[k])).filter(Boolean).join(' L');
const path=(s,a)=>s?`<path d="M${s}" fill="none" vector-effect="non-scaling-stroke" ${a}/>`:'';
svg.innerHTML=`<defs><linearGradient id="g" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#0071e3" stop-opacity=".16"/><stop offset="1" stop-color="#0071e3" stop-opacity="0"/></linearGradient></defs>
<path d="M0,280 L${line('net')} L${x(n-1)},280Z" fill="url(#g)"/>`
+path(line('target'),'stroke="#a1a1a6" stroke-width="1.5" stroke-dasharray="5 5"')
+path(line('net'),'stroke="#0071e3" stroke-width="2.5" stroke-linejoin="round"');
document.getElementById('axis').innerHTML=[0,Math.floor((n-1)/2),n-1].map(i=>`<span>${d[i].label}</span>`).join('');
const step=Math.pow(10,Math.floor(Math.log10(top_||1))), gap=top_/step>4?step:step/2;
for(let v=gap;v<top_;v+=gap) box.insertAdjacentHTML('afterbegin',`<div class="grid" style="top:${y(v)/2.8}%"><span>£${v>=1e6?v/1e6+'M':v/1e3+'K'}</span></div>`);
const cur=box.querySelector('.cursor'), tip=box.querySelector('.tip');
box.onmousemove=e=>{const r=box.getBoundingClientRect(), i=Math.max(0,Math.min(n-1,Math.round((e.clientX-r.left)/r.width*(n-1))));
 cur.style.display=tip.style.display='block'; cur.style.left=x(i)/10+'%';
 tip.style.left=Math.max(12,Math.min(88,x(i)/10))+'%'; tip.textContent=d[i].label+'  ·  £'+Math.round(d[i].net).toLocaleString('en-GB');};
box.onmouseleave=()=>{cur.style.display=tip.style.display='none'};
</script></body></html>"""


def write_dashboard(path, month, sales, months, variance, comments, products):
    now = months.loc[month]
    previous = str(pd.Period(month, "M") - 1)
    old = months.loc[previous] if previous in months.index else None

    def metric(label, key, fmt, good=True):
        return _metric(label, fmt(now[key]), now[key],
                       None if old is None else old[key], good)

    current = sales[sales["Month"] == month]
    countries = (current[current["Country"] != "United Kingdom"]
                 .groupby("Country")["Value"].sum().nlargest(6))
    data = [{"label": pd.Period(i, "M").strftime("%b %Y"), "net": float(r["net"]),
             "target": None if pd.isna(r["target"]) else float(r["target"])}
            for i, r in months.loc[:month].iterrows()]
    warnings = [c for c in comments if c.startswith("Warning")]
    notes = warnings + [c for c in comments[1:] if c not in warnings]

    page = PAGE
    for key, value in {
        "TITLE": pd.Period(month, "M").strftime("%B %Y"),
        "HEADLINE": ("This month is not complete yet." if warnings
                     else _headline(month, months, variance)),
        "NOTES": "<br>".join(escape(c) for c in notes),
        "METRICS": "".join([
            metric("Gross sales", "gross", _short),
            metric("Net sales", "net", _short),
            metric("Orders", "orders", lambda v: f"{v:,.0f}"),
            metric("Average order", "aov", _money),
            metric("Customers with ID", "customers", lambda v: f"{v:,.0f}"),
            metric("Cancellation rate", "cancel_rate", lambda v: f"{v:.1%}", False),
        ]),
        "EFFECTS": _effects(variance),
        "PRODUCTS": _ranking([(capwords(str(d)), v) for d, v in
                              zip(products["Description"][:6], products["Value"][:6])]),
        "COUNTRIES": _ranking([(NAMES.get(c, c), v) for c, v in countries.items()]),
        "TIMES": _order_times(current),
        "DATA": json.dumps(data),
    }.items():
        page = page.replace(f"__{key}__", value)
    path.write_text(page, encoding="utf-8")
