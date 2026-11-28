# YGO · Precio de decks a máxima rareza

Sitio estático gratis, con precios que se actualizan solos cada día.

## Publicar (GitHub Pages, ~5 min)
1. Crea un repositorio en GitHub y sube todo el contenido de esta carpeta (incluida `.github`).
2. En el repo: Settings → Pages → Source: **GitHub Actions**.
3. En la pestaña Actions corre "Actualizar precios y publicar" (o haz un push). Tu sitio queda en `https://TU-USUARIO.github.io/TU-REPO/`.

## Cómo funciona
- `build_data.py` baja la base de YGOPRODeck y genera `site/data.json` con la impresión más rara y la más cara de cada carta.
- `site/index.html` carga ese archivo y calcula todo en el navegador del usuario.
- Para cambiar la escala de rareza, edita `ORDER` en `build_data.py`.

## Probar en local
    python build_data.py
    python -m http.server -d site 8000   # abre http://localhost:8000

Datos: YGOPRODeck API. Precios aproximados (TCGplayer, USD).
