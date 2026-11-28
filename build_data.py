#!/usr/bin/env python3
"""Descarga la base de YGOPRODeck y genera site/data.json (liviano, ~1-2 MB).
Por carta guarda la impresión de mayor rareza y la más cara. Corre a diario en GitHub Actions."""
import json, sys, time, urllib.request
from pathlib import Path

API = "https://db.ygoprodeck.com/api/v7/cardinfo.php"
# De menos a más rara. Subjetivo: edítalo y vuelve a correr el build.
ORDER = ["Common", "Short Print", "Super Short Print", "Rare", "Super Rare", "Ultra Rare",
         "Gold Rare", "Secret Rare", "Premium Gold Rare", "Platinum Rare", "Mosaic Rare",
         "Shatterfoil Rare", "Starfoil Rare", "Collector's Rare", "Ultimate Rare",
         "Gold Secret Rare", "Extra Secret Rare", "Platinum Secret Rare", "Ghost Rare",
         "Ghost/Gold Rare", "Prismatic Secret Rare", "10000 Secret Rare",
         "Quarter Century Secret Rare", "Starlight Rare"]
RANK = {r.lower(): i for i, r in enumerate(ORDER)}


def rank(name, unknown):
    k = name.lower()
    if k in RANK:
        return RANK[k]
    best = max((i for r, i in RANK.items() if r in k), default=None)
    if best is None:
        unknown.add(name)
        return 0
    return best


def pp(s):
    try:
        return float(s.get("set_price") or 0)
    except ValueError:
        return 0.0


def kind(c):
    """0 monstruo, 1 hechizo, 2 trampa, 3 extra deck"""
    t = c.get("type", "")
    if any(x in t for x in ("Fusion", "Synchro", "XYZ", "Link")):
        return 3
    return 1 if "Spell" in t else 2 if "Trap" in t else 0


def generic_price(c):
    """Precio genérico de la carta (USD) cuando no hay precio por impresión."""
    for k in ("tcgplayer_price", "coolstuffinc_price", "ebay_price", "amazon_price"):
        try:
            v = float(c["card_prices"][0].get(k) or 0)
        except (KeyError, IndexError, ValueError):
            continue
        if v > 0:
            return v
    return 0.0


def build(db):
    """Fila: [nombre, set_rara, rareza_rara, precio_rara, set_cara, rareza_cara, precio_cara,
              0, id, tipo, arquetipo, estimado_rara, estimado_cara]
    estimado=1 -> el precio no es de esa impresión exacta (se muestra con ~)."""
    cards, ids, unknown = [], {}, set()
    for c in db:
        if c.get("type") in ("Skill Card", "Token"):
            continue
        allsets = c.get("card_sets") or []
        priced = [s for s in allsets if pp(s) > 0]
        g = generic_price(c)
        rk = lambda s: (rank(s["set_rarity"], unknown), pp(s))
        # impresión más cara
        if priced:
            p = max(priced, key=pp)
            cara = [p["set_code"], p["set_rarity"], pp(p), 0]
        elif allsets:
            p = max(allsets, key=rk)
            cara = [p["set_code"], p["set_rarity"], g, 1]
        else:
            cara = ["", "Sin impresiones", g, 1]
        # impresión más rara (entre TODAS, aunque no tenga precio propio)
        if allsets:
            r = max(allsets, key=rk)
            if pp(r) > 0:
                rara = [r["set_code"], r["set_rarity"], pp(r), 0]
            else:  # sin precio propio: cota inferior con la impresión más cara conocida
                est = pp(max(priced, key=pp)) if priced else g
                rara = [r["set_code"], r["set_rarity"], est, 1]
        else:
            rara = ["", "Sin impresiones", g, 1]
        idx = len(cards)
        cards.append([c["name"], *rara[:3], *cara[:3], 0, c["id"], kind(c),
                      c.get("archetype", ""), rara[3], cara[3]])
        # precio real en [3] y [6]; estimados en [11] y [12]
        cards[-1][3], cards[-1][6] = rara[2], cara[2]
        ids[str(c["id"])] = idx
        for im in c.get("card_images", []):
            ids.setdefault(str(im["id"]), idx)
    return {"v": 2, "updated": time.strftime("%Y-%m-%d", time.gmtime()), "c": cards, "i": ids}, unknown


if __name__ == "__main__":
    req = urllib.request.Request(API, headers={"User-Agent": "ygo-precios/1.0"})
    with urllib.request.urlopen(req, timeout=180) as r:
        db = json.loads(r.read())["data"]
    out, unknown = build(db)
    Path("site").mkdir(exist_ok=True)
    Path("site/data.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    cs = out["c"]
    est = sum(1 for r in cs if r[11])
    none = sum(1 for r in cs if r[3] == 0 and r[6] == 0)
    print(f"{len(cs)} cartas | {len(cs) - est} con precio propio de su impresión más rara | "
          f"{est} con precio estimado (~) | {none} sin ningún precio")
    if len(sys.argv) > 1:  # python build_data.py "Sky Striker"  -> muestra qué calculó
        q = sys.argv[1].lower()
        for r in cs:
            if q in r[0].lower() or q in (r[10] or "").lower():
                print(f"{r[0]:<42} rara: {r[2]} ${r[3]}{' ~' if r[11] else ''} | "
                      f"cara: {r[5]} ${r[6]}{' ~' if r[12] else ''}")
    if unknown:
        print("Rarezas no reconocidas (cuentan como Common):", sorted(unknown))