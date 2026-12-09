# Prompts para generar imágenes con ChatGPT

Las figuras con datos de este repositorio se generan con código (`src/figuras.py`). Las imágenes decorativas, como el banner o un resumen gráfico, se pueden pedir a ChatGPT con estos prompts. Antes de usar cualquier imagen generada, revisen que cada texto y cada número coincidan con el [reporte](../REPORTE.md).

## Banner del README (1280 × 640 px)

```text
Crea una ilustración horizontal de 1280 x 640 píxeles, estilo plano y técnico, fondo blanco con un degradado azul muy suave. A la izquierda, un antebrazo humano estilizado con dos parches de electrodos: uno en la cara interna (flexores) y otro en la cara externa (extensores), cada uno con un cable delgado. Los cables llegan a una placa ESP32 pequeña en el centro. Desde la placa salen dos ondas de señal EMG, una azul oscuro (#2979D9) y otra azul claro (#A3C4F0), que fluyen hacia la derecha. A la derecha, una mano robótica blanca y gris impresa en 3D, con cinco dedos movidos por servomotores visibles, cerrándose en un puño. Sin texto, sin logotipos y sin personas reconocibles. Iluminación suave y líneas limpias.
```

## Resumen gráfico del proyecto (1600 × 900 px)

```text
Crea un resumen gráfico horizontal de 1600 x 900 píxeles, estilo infografía científica plana, fondo blanco, paleta azul (#2979D9, #A3C4F0) con acentos verdes (#2E8B57) para lo que funcionó y rojos (#C0392B) para lo excluido. Muestra cinco pasos de izquierda a derecha, unidos por flechas, con estos títulos EXACTOS y nada más de texto:
1) "Adquisición" — antebrazo con dos electrodos, placa ESP32, onda EMG.
2) "Calidad" — un medidor con zona verde y zona roja.
3) "Rasgos" — una ventana de señal con 20 pequeñas barras.
4) "Modelo LDA" — dos nubes de puntos de colores separadas por una línea recta.
5) "Mano robótica" — mano robótica de cinco dedos con servos.
Debajo, una franja con estos dos textos EXACTOS: "Puño vs apertura: 97.9 % y 87.5 %" y "2 participantes analizados · 336 intentos". No agregues otros números, palabras ni logotipos.
```
