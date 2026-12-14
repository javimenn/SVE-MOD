"""Sprite del barco en movimiento para la escena de viaje (4 direcciones x 4 fotogramas de 192x96)."""
import os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
boat = Image.open(os.path.join(ASSETS, "z_Benidorm_muelle.png")).convert("RGBA").crop((0, 32, 192, 128))
cap = Image.open(os.path.join(ASSETS, "CaptainG", "sprites.png")).convert("RGBA")
boat.alpha_composite(cap.crop((0, 32, 16, 48 + 8)), (164, 44))   # el Capitan G en la proa (medio cuerpo)
sheet = Image.new("RGBA", (192 * 4, 96 * 4))
for row in range(4):
    frame = boat if row != 3 else boat.transpose(Image.FLIP_LEFT_RIGHT)
    for col in range(4):
        sheet.paste(frame, (col * 192, row * 96 + (1 if col % 2 else 0)))
sheet.crop((0, 0, 768, 384)).save(os.path.join(ASSETS, "Benidorm", "barco.png"))
print("ok barco.png")
