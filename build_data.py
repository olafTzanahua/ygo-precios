#!/usr/bin/env python3
"""Genera site/data.json combinando dos fuentes:
  1) YGOPRODeck: lista de cartas, ids, tipo, arquetipo (y precios de respaldo).
  2) tcgcsv.com (espejo diario de TCGplayer): precio de CADA impresión (set + rareza).
Por carta guarda la impresión de mayor rareza y la más cara.
Uso:  python build_data.py            |  python build_data.py "Sky Striker"  (muestra el detalle)
"""
import json, re, sys, time, unicodedata, urllib.request
from pathlib import Path

API = "https://db.ygoprodeck.com/api/v7/cardinfo.php"
TCG = "https://tcgcsv.com/tcgplayer"
UA = "ygo-precios/1.0"

# Si una impresión existe en "Unlimited" y en "1st Edition", usa el precio Unlimited (la versión estándar).
# Si solo existe en 1st Edition/Limited (típico de sets modernos), usa ese. Pon False para usar siempre el MÁS ALTO.
PREFER_UNLIMITED = False

# De menos a más rara. Subjetivo: edítalo y vuelve a correr el build.
ORDER = ["Common", "Short Print", "Super Short Print", "Rare", "Super Rare", "Ultra Rare",
         "Gold Rare", "Secret Rare", "Premium Gold Rare", "Platinum Rare", "Mosaic Rare",
         "Shatterfoil Rare", "Starfoil Rare", "Collector's Rare", "Ultimate Rare",
         "Gold Secret Rare", "Extra Secret Rare", "Platinum Secret Rare", "Ghost Rare",
         "Ghost/Gold Rare", "Prismatic Secret Rare", "10000 Secret Rare",
         "Quarter Century Secret Rare", "Starlight Rare"]
RANK = {r.lower(): i for i, r in enumerate(ORDER)}


def norm(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", "", s.lower().replace("&", "and"))


def rank(name, unknown):
    k = name.lower()
    if k in RANK:
        return RANK[k]
    best = max((i for r, i in RANK.items() if r in k), default=None)
    if best is None:
        unknown.add(name)
        return 0
    return best


def get(url, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read())
        except Exception:
            if k == tries - 1:
                raise
            time.sleep(3 * (k + 1))


# ---------------- tcgcsv (TCGplayer) ----------------
def pick_price(rows):
    """rows = precios (uno por subTypeName) de un producto."""
    def val(r):
        return float(r.get("marketPrice") or r.get("midPrice") or r.get("lowPrice") or 0)
    if PREFER_UNLIMITED:
        std = [r for r in rows if not re.search(r"\b(1st|limited)\b", (r.get("subTypeName") or "").lower())]
        v = max((val(r) for r in std), default=0.0)
        if v > 0:
            return v
    return max((val(r) for r in rows), default=0.0)


TRAIL = re.compile(r"\s*[\(\[]([^\)\]]*)[\)\]]\s*$")


def split_name(name):
    """'Raye (Alternate Art) (Quarter Century Secret Rare)' -> ('Raye', ['Alternate Art', 'Quarter Century Secret Rare'])"""
    tags, s = [], name
    while True:
        m = TRAIL.search(s)
        if not m:
            break
        tags.insert(0, m.group(1).strip())
        s = s[:m.start()]
    return (s.strip() or name), tags


def fetch_tcgplayer():
    """Devuelve ({nombre_norm: [(numero, rareza, precio, set, variante), ...]}, {nombre_norm: nombre_original})."""
    cats = get(f"{TCG}/categories")["results"]
    cat = next(c for c in cats if "yugioh" in (norm(c.get("name", "")), norm(c.get("displayName") or "")))
    groups = get(f"{TCG}/{cat['categoryId']}/groups")["results"]
    print(f"tcgcsv: categoría {cat['categoryId']} con {len(groups)} sets", flush=True)
    out, names = {}, {}
    for n, g in enumerate(groups, 1):
        try:
            prods = get(f"{TCG}/{cat['categoryId']}/{g['groupId']}/products")["results"]
            time.sleep(0.1)
            prices = get(f"{TCG}/{cat['categoryId']}/{g['groupId']}/prices")["results"]
            time.sleep(0.1)
        except Exception as e:
            print("  set omitido", g.get("name"), e, file=sys.stderr)
            continue
        by_prod = {}
        for r in prices:
            by_prod.setdefault(r["productId"], []).append(r)
        for p in prods:
            ext = {e["name"]: e["value"] for e in p.get("extendedData", [])}
            rar = ext.get("Rarity")
            if not rar or p["productId"] not in by_prod:
                continue
            price = pick_price(by_prod[p["productId"]])
            if price <= 0:
                continue
            base, tags = split_name(p["name"])  # quita "(Alternate Art)", "(Quarter Century Secret Rare)", etc.
            var = " · ".join(t for t in tags if norm(t) != norm(rar))
            item = (ext.get("Number", ""), rar, price, g.get("name", ""), var)
            out.setdefault(norm(base), []).append(item)
            names.setdefault(norm(base), base)
            if tags:  # por si el nombre real de la carta incluye paréntesis
                out.setdefault(norm(p["name"]), []).append(item)
        if n % 100 == 0:
            print(f"  {n}/{len(groups)} sets", flush=True)
    return out, names


# ---------------- YGOPRODeck ----------------
def pp(s):
    try:
        return float(s.get("set_price") or 0)
    except ValueError:
        return 0.0


def generic_price(c):
    for k in ("tcgplayer_price", "coolstuffinc_price", "ebay_price", "amazon_price"):
        try:
            v = float(c["card_prices"][0].get(k) or 0)
        except (KeyError, IndexError, ValueError):
            continue
        if v > 0:
            return v
    return 0.0


def kind(c):
    """0 monstruo, 1 hechizo, 2 trampa, 3 extra deck"""
    t = c.get("type", "")
    if any(x in t for x in ("Fusion", "Synchro", "XYZ", "Link")):
        return 3
    return 1 if "Spell" in t else 2 if "Trap" in t else 0


def build(db, tc=None):
    """Fila: [nombre, set_rara, rareza_rara, precio_rara, set_cara, rareza_cara, precio_cara,
              0, id, tipo, arquetipo, estimado_rara, estimado_cara]
    estimado=1 -> precio aproximado (se muestra con ~). Con datos de TCGplayer es siempre 0."""
    tc = tc or {}
    cards, ids, unknown, from_tcg, prints = [], {}, set(), 0, {}
    for c in db:
        if c.get("type") in ("Skill Card", "Token"):
            continue
        idx = len(cards)
        P = tc.get(norm(c["name"]))
        if P:
            from_tcg += 1
            prints[idx] = [[x[3], x[0], x[1], x[2], x[4], 0] for x in sorted(P, key=lambda x: -x[2])]
            r = max(P, key=lambda x: (rank(x[1], unknown), x[2]))
            p = max(P, key=lambda x: x[2])
            row = [c["name"], r[0], r[1], r[2], p[0], p[1], p[2], 0, c["id"], kind(c),
                   c.get("archetype", ""), 0, 0]
        else:  # respaldo: precios por impresión de YGOPRODeck (incompletos) o precio genérico
            allsets = c.get("card_sets") or []
            prints[idx] = [[x.get("set_name", ""), x.get("set_code", ""), x.get("set_rarity", ""), pp(x), "", 1]
                           for x in sorted(allsets, key=lambda x: -pp(x))]
            priced = [s for s in allsets if pp(s) > 0]
            g = generic_price(c)
            rk = lambda s: (rank(s["set_rarity"], unknown), pp(s))
            if priced:
                p = max(priced, key=pp)
                cara = [p["set_code"], p["set_rarity"], pp(p), 1]
            elif allsets:
                p = max(allsets, key=rk)
                cara = [p["set_code"], p["set_rarity"], g, 1]
            else:
                cara = ["", "Sin impresiones", g, 1]
            if allsets:
                r = max(allsets, key=rk)
                est = pp(r) if pp(r) > 0 else (pp(max(priced, key=pp)) if priced else g)
                rara = [r["set_code"], r["set_rarity"], est, 1]
            else:
                rara = ["", "Sin impresiones", g, 1]
            row = [c["name"], rara[0], rara[1], rara[2], cara[0], cara[1], cara[2], 0, c["id"],
                   kind(c), c.get("archetype", ""), rara[3], cara[3]]
        cards.append(row)
        ids[str(c["id"])] = idx
        for im in c.get("card_images", []):
            ids.setdefault(str(im["id"]), idx)
    out = {"v": 2, "updated": time.strftime("%Y-%m-%d", time.gmtime()), "c": cards, "i": ids}
    return out, unknown, from_tcg, prints


if __name__ == "__main__":
    db = get(API)["data"]
    tc, names = {}, {}
    try:
        tc, names = fetch_tcgplayer()
    except Exception as e:
        print("AVISO: no se pudo leer tcgcsv; uso solo YGOPRODeck (precios menos precisos):", e, file=sys.stderr)
        tc = {}
    out, unknown, from_tcg, prints = build(db, tc)
    Path("site").mkdir(exist_ok=True)
    Path("site/data.json").write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    Path("site/prints.json").write_text(json.dumps(
        {"v": 1, "p": {str(k): v for k, v in prints.items() if v}}, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    cardkeys = {norm(c["name"]) for c in db}
    unmatched = [names[k] for k in names if k not in cardkeys]
    print(f"{len(unmatched)} nombres de TCGplayer sin carta equivalente en YGOPRODeck. Ejemplos: {unmatched[:15]}")
    cs = out["c"]
    est = sum(1 for r in cs if r[11])
    none = sum(1 for r in cs if r[3] == 0 and r[6] == 0)
    print(f"{len(cs)} cartas | {from_tcg} con precios por impresión de TCGplayer | "
          f"{est} con precio estimado (~) | {none} sin ningún precio")
    if unknown:
        print("Rarezas no reconocidas (cuentan como Common):", sorted(unknown))
    if len(sys.argv) > 1:
        q = sys.argv[1].lower()
        for r in cs:
            if q in r[0].lower() or q in (r[10] or "").lower():
                print(f"{r[0]:<42} rara: {r[2]} ${r[3]:.2f}{' ~' if r[11] else ''} | "
                      f"cara: {r[5]} {r[4]} ${r[6]:.2f}{' ~' if r[12] else ''}")
