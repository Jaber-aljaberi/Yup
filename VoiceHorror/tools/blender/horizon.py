"""جبال الأفق: paints a far escarpment, flat-topped like Tuwaiq, along the horizon of the night sky.
python horizon.py <clean sky.jpg> <out.jpg>. Run it on the clean sky, not on its own output."""
import sys
import numpy as np
from PIL import Image


def ridge(w, seed, tall, flat):
    """Height in degrees for every column: mesas with steep ends, worn on top, and the gaps between them."""
    r = np.random.default_rng(seed); x = np.arange(w) / w * 2 * np.pi; n = sum(np.sin(x * k + r.uniform(0, 6.3)) * k ** -0.75 for k in range(2, 26)); n /= n.std()
    m = 1 / (1 + np.exp(-(n + 0.15) * flat)); fine = sum(np.sin(x * k + r.uniform(0, 6.3)) * k ** -1.1 for k in range(30, 900, 7)); step = np.floor((n + 3) * 1.6) / 1.6 - 2.5
    return tall * m * (0.74 + 0.16 * np.clip(step, -1, 1.5)) + tall * 0.10 * fine / fine.std() * 0.5 + 0.35


def main(src, out):
    a = np.asarray(Image.open(src).convert("RGB"), np.float32) / 255; h, w = a.shape[:2]; lin = a ** 2.2; el = (0.5 - (np.arange(h)[:, None] + 0.5) / h) * 180; r = np.random.default_rng(3)
    for seed, tall, flat, dark in ((11, 5.2, 9, 0.62), (23, 2.6, 14, 0.40)):     # the far wall, then a nearer and darker one
        top = ridge(w, seed, tall, flat)[None, :]; k = np.clip((top - el) / 0.09 + 0.5, 0, 1); depth = np.clip((top - el) / tall, 0, 1); beds = 1 + 0.03 * np.sin(el * 14 + 0.6 * np.sin(np.arange(w) / w * 2 * np.pi * 9))
        col = np.array((0.0135, 0.0165, 0.0235)) * dark * (0.80 + 0.75 * depth[..., None] ** 1.5) * beds[..., None]; k = k * (el > -6); lin = lin * (1 - k[..., None]) + col * k[..., None]
    o = np.clip(lin, 0, 1) ** (1 / 2.2) + r.normal(0, 0.0022, (h, w, 1)); Image.fromarray((np.clip(o, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out, quality=94)


if __name__ == "__main__":
    main(*sys.argv[1:3])
