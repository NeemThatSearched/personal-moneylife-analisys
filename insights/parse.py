"""Чтение PDF «Справка о движении средств» Т-Банка (заказывается в приложении: счёт → Заказать справку)."""
import re

ROW = re.compile(
    r"^(\d{2}\.\d{2}\.\d{4})\s+(\d{2}\.\d{2}\.\d{4})\s+"
    r"([+-][\d   ]+\.\d{2}) ₽\s+([+-][\d   ]+\.\d{2}) ₽\s+(.*?)\s+(\d{4}|—)\s*$"
)
TIME = re.compile(r"^(\d{2}:\d{2})\s+(\d{2}:\d{2})(?:\s+(.*))?$")
SKIP = ("Дата и время", "операции", "АО «ТБанк»", "БИК ", "Пополнения:", "Расходы:")


def _num(s):
    return float(re.sub(r"[\s  ]", "", s).replace(",", "."))


def pdf_text(path):
    import pdfplumber
    with pdfplumber.open(path) as pdf:
        return "\n".join((p.extract_text(layout=True) or "") for p in pdf.pages)


def parse_text(text):
    lines = text.splitlines()
    meta = {}
    for l in lines[:60]:
        m = re.search(r"Номер договора:\s*(\S+)", l)
        if m: meta["contract"] = m[1]
        m = re.search(r"за период с ([\d.]+) по ([\d.]+)", l)
        if m: meta["period"] = (m[1], m[2])
    rows, cur = [], None
    for raw in lines:
        l = raw.strip()
        if not l:
            continue
        m = ROW.match(l)
        if m:
            if cur: rows.append(cur)
            cur = {"date": m[1], "time": "", "amount": _num(m[3]), "description": m[5].strip()}
            continue
        if cur is None or l.startswith(SKIP) or re.fullmatch(r"\d+", l):
            continue
        t = TIME.match(l)
        if t and not cur["time"]:
            cur["time"] = t[1]
            if t[3]: cur["description"] += " " + t[3].strip()
        elif raw.startswith(" " * 30):      # продолжение описания на следующей строке
            cur["description"] += " " + l
        else:
            rows.append(cur); cur = None
    if cur: rows.append(cur)
    for r in rows:
        r["description"] = " ".join(r["description"].split())
    totals = {k: _num(v) for k, v in re.findall(r"(Пополнения|Расходы):\s+([\d\s ,.]+?)\s*₽", text)}
    return meta, rows, totals


def parse_pdf(path):
    meta, rows, totals = parse_text(pdf_text(path))
    plus = round(sum(r["amount"] for r in rows if r["amount"] > 0), 2)
    minus = round(-sum(r["amount"] for r in rows if r["amount"] < 0), 2)
    ok = (not totals) or (abs(totals.get("Пополнения", plus) - plus) < 1 and abs(totals.get("Расходы", minus) - minus) < 1)
    return meta, rows, {"ok": ok, "plus": plus, "minus": minus, "bank": totals}
