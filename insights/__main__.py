"""Запуск: python -m insights [файлы.pdf ...] [--demo]
Без аргументов берёт все PDF из папки «выписки» рядом с программой."""
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

from . import analyze, demo, report
from .parse import parse_pdf

ROOT = Path(__file__).resolve().parent.parent
INBOX = ROOT / "выписки"
OUT = ROOT / "отчёт.html"


def open_path(p):
    try:
        if sys.platform.startswith("win"): os.startfile(p)          # noqa
        elif sys.platform == "darwin": subprocess.run(["open", str(p)])
        else: subprocess.run(["xdg-open", str(p)], stderr=subprocess.DEVNULL)
    except Exception:
        pass


def main(argv):
    INBOX.mkdir(exist_ok=True)
    want_demo = "--demo" in argv
    files = [Path(a) for a in argv if a.lower().endswith(".pdf")] or sorted(INBOX.rglob("*.pdf"))
    rules = analyze.load_rules(ROOT / "категории.txt")

    if want_demo or not files:
        if not want_demo:
            print("\nВ папке «выписки» пока нет PDF.")
            print("Закажи в приложении Т-Банка: счёт → «Заказать справку» → «О движении средств» → период за год,")
            print("и положи файлы в папку:", INBOX)
            open_path(INBOX)
            ans = input("\nНажми Enter, чтобы посмотреть демо на выдуманных данных (или напиши «нет»): ").strip().lower()
            if ans.startswith("н"): return
        rows = demo.generate()
        d = analyze.merge([("demo", rows)])
        is_demo = True
    else:
        parsed = []
        print(f"\nЧитаю выписки: {len(files)} шт.")
        for f in files:
            try:
                meta, rows, chk = parse_pdf(f)
            except Exception as e:
                print(f"  ✗ {f.name}: не получилось прочитать ({e})"); continue
            mark = "✓" if chk["ok"] else "⚠ суммы не сошлись с итогами банка — часть операций могла не распознаться"
            print(f"  {mark} {f.name}: {len(rows)} операций")
            if rows: parsed.append((meta.get("contract", f.stem), rows))
        if not parsed:
            print("Не нашёл ни одной операции. Это точно «Справка о движении средств» Т-Банка в PDF?"); return
        d = analyze.merge(parsed)
        is_demo = False

    d = analyze.classify(d, rules)
    print("Считаю…")
    data = analyze.build(d)
    data["demo"] = is_demo
    report.render(data, OUT)
    print("Готово:", OUT)
    try:
        webbrowser.open(OUT.as_uri())
    except Exception:
        open_path(OUT)


if __name__ == "__main__":
    main(sys.argv[1:])
