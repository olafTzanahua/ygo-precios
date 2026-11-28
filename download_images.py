#!/usr/bin/env python3
"""Descarga las imágenes pequeñas de todas las cartas a ./images/ (reanudable).
Antes corre: python build_data.py   (para generar site/data.json)
Uso: python download_images.py   -> crea images/<id>.jpg
Volver a correrlo solo baja las cartas nuevas."""
import json, sys, time, urllib.request
from pathlib import Path

SRC = "https://images.ygoprodeck.com/images/cards_small/{}.jpg"
out = Path("images")
out.mkdir(exist_ok=True)
data = json.loads(Path("site/data.json").read_text(encoding="utf-8"))
ids = sorted({row[8] for row in data["c"]})

for n, i in enumerate(ids, 1):
    f = out / f"{i}.jpg"
    if f.exists():
        continue
    try:
        req = urllib.request.Request(SRC.format(i), headers={"User-Agent": "ygo-precios/1.0"})
        tmp = f.with_suffix(".tmp")
        tmp.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        tmp.rename(f)
    except Exception as e:
        print("falló", i, e, file=sys.stderr)
    time.sleep(0.1)  # ~10 por segundo, para no saturar
    if n % 500 == 0:
        print(f"{n}/{len(ids)}")
print("Listo.")