# Renders de tienda en paralelo (Studio, M1, M3)

Cada Mac renderiza su lista con el mismo script, encuadre, luz y tamaño que la Studio:
1920x2400, fondo transparente (alfa), WebP calidad 90, sombra suave de contacto.

```bash
cd taller-de-letras-assets && git pull
python3 trabajo/render_lista.py trabajo/m1.txt     # o trabajo/m3.txt
```

- Requiere Blender 5.x en /Applications (o variable BLENDER=/ruta/al/binario). cwebp es opcional.
- Salida por pluma (4 vistas): `renders_tienda/<penId>-cerrada.webp`, `-capuchon.webp` (detalle de capuchón y clip), `-abierta.webp` y `-plumin.webp` (detalle del plumín).
- Salta lo que ya existe; se puede cortar y relanzar. Log en `trabajo/log_<lista>.txt`.
- Al terminar: `git add renders_tienda trabajo/log_*.txt && git commit -m "renders <mac>" && git pull --rebase && git push`.
- La Studio revisa cada render contra la foto y pone `r` y `ok` en catalogo3d.json. No editen catalogo3d.json.

Scripts: `render_tienda.py` (plumas), `render_objeto.py` (tintas/accesorios), `render_lista.py` (lote).

## Nota 18-dic
La M1 no arrancó: la Studio toma sus 21 piezas (m1.txt). Si la M3 ya empezó con la versión de 2 vistas, haga git pull y relance: completará capuchon y plumin.

## Nota 18-dic (noche): M3 → trabajo/m3c.txt
Las listas m1/m3/m3b tenían familias que todavía no pasan la revisión (Skeleton, Antique, Pocket, Travia, Cambridge…).
La M3 deja m3.txt y corre `python3 trabajo/render_lista.py trabajo/m3c.txt --samples 48` (7 Izumo + 8 Plaisir, ya revisadas en forma y color). Primero `git pull`.

## 18-dic (tarde): luz de estudio → M3 corre trabajo/m3e.txt
Nueva luz de estudio (tiras largas, bisel, AgX Punchy). Sale en `renders_estudio/` (no toca `renders_tienda/`).
```bash
cd taller-de-letras-assets && git pull
TDL_ESTUDIO=1 python3 trabajo/render_lista.py trabajo/m3e.txt --samples 96
git add renders_estudio trabajo/log_m3e.txt && git commit -m "estudio m3" && git pull --rebase && git push
```
Se puede subir a medias (cada pluma terminada) y relanzar; salta lo que ya existe.
