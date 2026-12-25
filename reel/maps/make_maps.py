"""Turn NASA's Moon and Earth maps into the small web images the film uses.

Moon: SVS "CGI Moon Kit" (4720), lroc_color_16bit_srgb_8k.tif and ldem_16_uint.tif, from assets.science.nasa.gov.
Earth: Blue Marble, clouds and night lights as shipped in the npm package three-globe 2.45.7 (unpacked to package/).
python make_maps.py <folder with the downloads> <output folder>"""
import sys, numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
src, out = sys.argv[1], sys.argv[2]
W, H = 4096, 2048
# Moon colour: average the 8k map down.
def tif16(p):
    import tifffile
    return tifffile.imread(p)
c = tif16(src + "/lroc_color_16bit_srgb_8k.tif").astype(np.float32)
c = c[..., :3]; print("moon", c.shape, c.min(), np.percentile(c, 99.9))
c = c.reshape(H, 2, W, 2, 3).mean((1, 3)); c = np.clip(c / 65535, 0, 1)
Image.fromarray((c * 255 + 0.5).astype(np.uint8)).save(out + "/moon.webp", quality=84, method=6)
# Moon relief: slopes toward east and north, from heights in half metres. East on top, north below, 0.5 is level.
h = tif16(src + "/ldem_16_uint.tif").astype(np.float32) * 0.5; print("height range m", h.min(), h.max(), h.shape)
hh = np.asarray(Image.fromarray(h, "F").resize((W, H), Image.LANCZOS)); R = 1737400.0
lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi; dy = np.pi * R / H; dx = dy * np.maximum(np.cos(lat), 0.05)[:, None]
e = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) / (2 * dx); n = np.zeros_like(hh); n[1:-1] = (hh[:-2] - hh[2:]) / (2 * dy)
print("slope 99.9%", np.percentile(np.abs(e), 99.9), np.percentile(np.abs(n), 99.9))
enc = lambda s: (np.clip(0.5 + 0.5 * np.sign(s) * np.sqrt(np.minimum(np.abs(s) / 0.5, 1)), 0, 1) * 255 + 0.5).astype(np.uint8)
Image.fromarray(np.vstack([enc(e), enc(n)])).convert("RGB").save(out + "/moon_slopes.webp", quality=58, method=6)
# Earth
g = src + "/package/example/"
Image.open(g + "img/earth-blue-marble.jpg").convert("RGB").save(out + "/earth.webp", quality=84, method=6)
# City lights stand out from the dim blue map behind them, so subtract that. The ice caps are left out.
night = np.asarray(Image.open(g + "img/earth-night.jpg").convert("RGB")).astype(np.float32) @ [0.3, 0.6, 0.1]
back = np.asarray(Image.fromarray(np.uint8(night)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(8))).astype(np.float32)
night = np.clip((night - back - 14) * 2, 0, 255); la = (np.arange(H) + 0.5) / H * 180; night[(la < 18) | (la > 146)] = 0
Image.fromarray(np.uint8(night)).resize((2048, 1024), Image.LANCZOS).convert("RGB").save(out + "/night.webp", quality=75, method=6)
cl = Image.open(g + "clouds/clouds.png").convert("RGBA"); a = np.asarray(cl).astype(np.float32); print("cloud alpha", a[..., 3].min(), a[..., 3].max(), "rgb", a[..., :3].min(), a[..., :3].max())
al = a[..., 3] * a[..., :3].mean(2) / 255; Image.fromarray(np.uint8(al)).convert("RGB").save(out + "/clouds.webp", quality=70, method=6)
