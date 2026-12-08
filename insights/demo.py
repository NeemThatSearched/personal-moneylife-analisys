"""Выдуманный год трат — чтобы посмотреть, как выглядит отчёт, без своих выписок."""
import numpy as np
import pandas as pd


def generate(end=None, seed=11):
    rng = np.random.default_rng(seed)
    end = pd.Timestamp(end or pd.Timestamp.today().normalize())
    start = end - pd.Timedelta(days=364)
    rows = []

    def add(day, hour, amount, desc):
        minute = int(rng.integers(0, 60))
        rows.append({"date": day.strftime("%d.%m.%Y"), "time": f"{int(hour) % 24:02d}:{minute:02d}",
                     "amount": round(float(amount), 2), "description": desc})

    for day in pd.date_range(start, end):
        wd, dom = day.dayofweek, day.day
        k = (day - start).days / 364                       # 0..1 — доля прошедшего года
        payday = dom in (10, 25)
        mood = 1.25 if (dom in (10, 11, 25, 26)) else 1.0  # после зарплаты траты чуть смелее
        if payday:
            add(day, 9, 82000, "Пополнение. Работодатель ООО Ромашка")
            add(day, 10, -15000, "Внутренний перевод на договор 0000000000")
        # кофе: по будням утром почти каждый день, цена подросла летом
        if wd < 5 and rng.random() < 0.82:
            add(day, rng.normal(9.3, 0.6), (220 if k < 0.55 else 265) + rng.integers(-2, 3) * 10, "Оплата в PENKA COFFEE MOSCOW RUS")
        if wd >= 5 and rng.random() < 0.35:
            add(day, rng.normal(12.5, 1), 290, "Оплата в ZERNO COFFEE MOSCOW RUS")
        # продукты: у дома 3–4 раза в неделю, большой магазин по субботам
        if rng.random() < 0.5:
            add(day, rng.normal(19.5, 1.2), rng.lognormal(np.log(650), 0.45) * mood, "Оплата в PRODUKTY U DOMA MOSCOW RUS")
        if wd == 5 and rng.random() < 0.8:
            add(day, rng.normal(13, 1.5), rng.lognormal(np.log(3200), 0.3), "Оплата в SUPERMARKET GLOBAL MOSCOW RUS")
        # доставка: с июня заметно чаще (смена режима)
        if rng.random() < (0.10 if k < 0.5 else 0.30) * (1.4 if wd >= 4 else 1):
            add(day, rng.normal(21, 1), rng.lognormal(np.log(1150), 0.3), "Оплата в YANDEX*EDA MOSCOW RUS")
        # кафе и бары: пятница-суббота
        if wd in (4, 5) and rng.random() < 0.55 * mood:
            add(day, rng.normal(20.5, 1.5), rng.lognormal(np.log(2300), 0.4), "Оплата в RESTORAN TBILISI MOSCOW RUS")
        if wd < 5 and rng.random() < 0.25:
            add(day, rng.normal(13.5, 0.7), rng.lognormal(np.log(480), 0.25), "Оплата в STOLOVAYA NO1 MOSCOW RUS")
        # такси и метро
        if wd < 5 and rng.random() < 0.85:
            add(day, rng.normal(8.6, 0.4), 70 if k < 0.6 else 75, "Оплата в METRO TROIKA MOSCOW RUS")
        if rng.random() < (0.12 if wd < 4 else 0.35):
            add(day, rng.normal(23, 1.2), rng.lognormal(np.log(520), 0.35), "Оплата в YANDEX.GO MOSCOW RUS")
        # игры: всплесками по выходным
        if wd >= 5 and rng.random() < 0.12:
            add(day, rng.normal(22, 1.5), rng.choice([499, 899, 1299, 2499]), "Оплата в STEAM GAMES")
        # подписки
        if dom == 12: add(day, 6, 399, "Оплата в YANDEX.PLUS MOSCOW RUS")
        if dom == 3: add(day, 6, 550, "Оплата в T2_ MOBILE MOSCOW RUS")
        if dom == 20 and k > 0.3: add(day, 6, 299, "Оплата в KINOPOISK MOSCOW RUS")
        # прочее и крупное
        if rng.random() < 0.06: add(day, rng.normal(18, 2), rng.lognormal(np.log(700), 0.5), "Оплата в APTEKA ZDOROVYE MOSCOW RUS")
        if rng.random() < 0.05: add(day, rng.normal(19, 2), rng.lognormal(np.log(3500), 0.5), "Оплата в WILDBERRIES MOSCOW RUS")
        if rng.random() < 0.03: add(day, rng.normal(17, 2), rng.lognormal(np.log(1200), 0.6), "Оплата в KINO FORMULA MOSCOW RUS")
        if rng.random() < 0.08: add(day, rng.normal(20, 2), rng.lognormal(np.log(1500), 0.7), "Внешний перевод по номеру телефона +70000000000")
        if rng.random() < 0.006: add(day, 15, rng.choice([18990, 32990, 54990]), "Оплата в DNS SHOP MOSCOW RUS")
        if rng.random() < 0.012: add(day, 16, rng.lognormal(np.log(7000), 0.3), "Оплата в ZARA MOSCOW RUS")
        if dom == 1: add(day, 12, 1200, "Оплата в BARBERSHOP BORODA MOSCOW RUS")
    for r in rows:
        if not r["description"].startswith(("Пополнение", "Внутренний")) and r["amount"] > 0:
            r["amount"] = -r["amount"]
    return rows
