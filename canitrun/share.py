"""كارت مشاركة النتيجة (PNG) لديسكورد والجروبات."""
from PIL import Image, ImageDraw, ImageFont

from . import DISCORD_URL

try:
    import arabic_reshaper
    try:
        from bidi import get_display  # python-bidi 0.5+
    except ImportError:
        from bidi.algorithm import get_display  # python-bidi 0.4.x
except ImportError:  # يشتغل بدون تشكيل لو المكتبات مش موجودة
    arabic_reshaper = None


def ar(text):
    if arabic_reshaper is None:
        return text
    return get_display(arabic_reshaper.reshape(text))


def _font(size, bold=False):
    for name in ("segoeuib.ttf" if bold else "segoeui.ttf", "tahoma.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_card(hw, game, result, channel, path):
    W, H = 1200, 675
    img = Image.new("RGB", (W, H), "#0f1115")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((30, 30, W - 30, H - 30), 28, fill="#181b22", outline=result["color"], width=4)
    R = W - 80  # الحافة اليمين (النص عربي)

    d.text((R, 60), ar("هتشتغل ولا لأ؟  •  CanItRun"), font=_font(30), fill="#8b93a7", anchor="ra")
    d.text((R, 110), ar(game["name"]), font=_font(64, True), fill="#ffffff", anchor="ra")

    d.rounded_rectangle((R - 560, 205, R, 285), 40, fill=result["color"])
    d.text((R - 280, 245), ar(result["label"]), font=_font(40, True), fill="#0f1115", anchor="mm")
    fps = f"{result['fps']} FPS  ({result['res']} {result['preset']})" if result["fps"] else "—"
    d.text((R, 305), ar("الفريمات المتوقعة: ") + fps, font=_font(36), fill="#e5e7eb", anchor="ra")

    y = 375
    for line in (
        f"المعالج: {hw['cpu_name']}",
        f"كارت الشاشة: {hw['gpu_name']}",
        f"الرامات: {hw['ram_total']:g} GB  •  {hw['device']}",
    ):
        d.text((R, y), ar(line), font=_font(28), fill="#cbd5e1", anchor="ra")
        y += 46
    d.text((R, y + 6), ar(result["bottleneck"].replace("👌", "")), font=_font(28), fill=result["color"], anchor="ra")

    d.text((R, H - 85), ar(f"القناة: {channel}") if channel else "", font=_font(30, True), fill="#ffffff", anchor="ra")
    d.text((80, H - 85), DISCORD_URL.replace("https://", ""), font=_font(28), fill="#5865f2", anchor="la")
    img.save(path)
    return path
