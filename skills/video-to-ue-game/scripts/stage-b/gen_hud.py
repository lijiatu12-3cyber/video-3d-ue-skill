# -*- coding: utf-8 -*-
"""生成 UE HUD 用的中文 UI 贴图（PIL 绘制，2x 超采样）。
输出到 <脚本目录>/../assets_v2/ui/*.png（与 ue_build.py 读取的目录一致）。
文字是悦己阅读室的（标题/提示/Toast），新项目的 HUD 文案按需求改这里再重跑。
"""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets_v2', 'ui')
os.makedirs(OUT, exist_ok=True)

FONT_REG = r'C:\Windows\Fonts\msyh.ttc'
FONT_BOLD = r'C:\Windows\Fonts\msyhbd.ttc'
PURPLE = (86, 54, 140, 255)
PURPLE_D = (64, 38, 112, 255)
INK = (38, 34, 44, 255)
MUTED = (92, 86, 104, 255)
WHITE = (255, 255, 255, 255)

SS = 2


def font(path, size):
    return ImageFont.truetype(path, size * SS)


def canvas(w, h):
    im = Image.new('RGBA', (w * SS, h * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def save(im, name, w, h):
    im = im.resize((w, h), Image.LANCZOS)
    p = os.path.join(OUT, name)
    im.save(p)
    print('wrote', name, im.size)


def pill(im, box, radius, fill, outline=None, width=0):
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def shadow_pill(w, h, radius, fill=(255, 255, 255, 232), border=(86, 54, 140, 36), glow=True):
    im, d = canvas(w, h)
    if glow:
        for i in range(6, 0, -1):
            a = int(26 * (1 - i / 7.0))
            d.rounded_rectangle((6 * SS - i * SS, 8 * SS - i * SS, (w - 6) * SS + i * SS, (h - 10) * SS + i * SS),
                                radius=(radius + i) * SS, fill=(40, 24, 70, a))
    d.rounded_rectangle((6 * SS, 4 * SS, (w - 6) * SS, (h - 8) * SS), radius=radius * SS, fill=fill,
                        outline=border, width=max(1, int(1.2 * SS)))
    return im, d


def heart_logo(im, x, y, s, color=PURPLE):
    """小爱心图标（带高光）"""
    d = ImageDraw.Draw(im)
    cx, cy = x + s / 2, y + s / 2
    r = s * 0.28
    d.ellipse((cx - r * 2.05, cy - r * 1.55, cx - 0.02 * r, cy + r * 0.55), fill=color)
    d.ellipse((cx + 0.02 * r, cy - r * 1.55, cx + r * 2.05, cy + r * 0.55), fill=color)
    d.polygon([(cx - r * 2.0, cy + r * 0.05), (cx + r * 2.0, cy + r * 0.05), (cx, cy + r * 2.35)], fill=color)
    # 白色小字"悦"的感觉：留一条白色弧线
    d.arc((cx - r * 0.95, cy - r * 1.25, cx + r * 0.95, cy + r * 0.65), 200, 340, fill=(255, 255, 255, 235), width=max(2, int(s * 0.055)))


def keycap(d, x, y, w, h, label, size=18):
    d.rounded_rectangle((x, y, x + w, y + h), radius=8 * SS, fill=(86, 54, 140, 255))
    d.rounded_rectangle((x, y, x + w, y + h - 4 * SS), radius=8 * SS, fill=(102, 68, 162, 255))
    f = font(FONT_BOLD, size)
    tw = d.textlength(label, font=f)
    bb = d.textbbox((0, 0), label, font=f)
    th = bb[3] - bb[1]
    d.text((x + (w - tw) / 2, y + (h - 4 * SS - th) / 2 - bb[1]), label, font=f, fill=WHITE)


def text_center(d, cx, cy, s, f, fill):
    bb = d.textbbox((0, 0), s, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text((cx - tw / 2 - bb[0], cy - th / 2 - bb[1]), s, font=f, fill=fill)


# ---------------------------------------------------------------- 顶部信息条
w, h = 980, 136
im, d = shadow_pill(w, h, 24, fill=(255, 255, 255, 226), border=(86, 54, 140, 40))
heart_logo(im, 26 * SS, 30 * SS, 62 * SS)
f_title = font(FONT_BOLD, 34)
d.text((100 * SS, 26 * SS), '悦己阅读室', font=f_title, fill=PURPLE_D)
f_sub = font(FONT_REG, 15)
d.text((102 * SS, 74 * SS), '第一人称漫游 Demo  ·  Unity of the Reading Room', font=f_sub, fill=MUTED)
f_key = font(FONT_REG, 14)
kx = 102 * SS
d.text((kx, 100 * SS), 'WASD 移动   鼠标 环视   E / 左键 拿起·放下   Esc 释放鼠标', font=f_key, fill=(112, 104, 124, 255))
save(im, 'T_HudHeader.png', w, h)

# ---------------------------------------------------------------- 准星提示条（可拾取 / 可放下）
w, h = 500, 78
im, d = shadow_pill(w, h, 39, fill=(255, 255, 255, 238), border=(214, 160, 58, 140))
keycap(d, 26 * SS, 21 * SS, 40 * SS, 36 * SS, 'E')
f = font(FONT_BOLD, 22)
d.text((80 * SS, 24 * SS), '拿起坐垫', font=f, fill=PURPLE_D)
f2 = font(FONT_REG, 14)
d.text((192 * SS, 31 * SS), '或 点击鼠标左键', font=f2, fill=MUTED)
# 琥珀色小圆点
d.ellipse((452 * SS, 31 * SS, 468 * SS, 47 * SS), fill=(232, 176, 66, 255))
save(im, 'T_HudPromptPick.png', w, h)

w, h = 500, 78
im, d = shadow_pill(w, h, 39, fill=(255, 255, 255, 238), border=(140, 120, 190, 130))
keycap(d, 26 * SS, 21 * SS, 40 * SS, 36 * SS, 'E')
f = font(FONT_BOLD, 22)
d.text((80 * SS, 24 * SS), '放下坐垫', font=f, fill=PURPLE_D)
f2 = font(FONT_REG, 14)
d.text((192 * SS, 31 * SS), '或 点击鼠标左键', font=f2, fill=MUTED)
d.ellipse((452 * SS, 31 * SS, 468 * SS, 47 * SS), fill=(120, 96, 180, 255))
save(im, 'T_HudPromptDrop.png', w, h)

# ---------------------------------------------------------------- Toast 提示
def toast(name, w, h, text, accent=(86, 54, 140, 255), text_color=INK, icon='dot'):
    im, d = shadow_pill(w, h, 28, fill=(255, 255, 255, 242), border=(86, 54, 140, 50))
    if icon == 'dot':
        d.ellipse((26 * SS, (h / 2 - 8) * SS, 42 * SS, (h / 2 + 8) * SS), fill=accent)
    elif icon == 'check':
        d.ellipse((24 * SS, (h / 2 - 10) * SS, 44 * SS, (h / 2 + 10) * SS), fill=accent)
        d.line([(29 * SS, (h / 2) * SS), (33 * SS, (h / 2 + 4) * SS), (40 * SS, (h / 2 - 4) * SS)], fill=WHITE, width=3 * SS)
    elif icon == 'warn':
        d.ellipse((24 * SS, (h / 2 - 10) * SS, 44 * SS, (h / 2 + 10) * SS), fill=(214, 140, 50, 255))
        d.rectangle((32 * SS, (h / 2 - 6) * SS, 36 * SS, (h / 2 + 2) * SS), fill=WHITE)
        d.ellipse((32 * SS, (h / 2 + 4) * SS, 36 * SS, (h / 2 + 8) * SS), fill=WHITE)
    f = font(FONT_BOLD, 20)
    text_center(d, (w / 2 + 14) * SS, (h / 2 - 2) * SS, text, f, text_color)
    save(im, name, w, h)


toast('T_HudToastPicked.png', 430, 64, '已拿起坐垫 · 再按 E 放下', icon='check')
toast('T_HudToastDropped.png', 380, 64, '已放下坐垫', icon='check')
toast('T_HudToastWelcome.png', 430, 64, '欢迎来到悦己阅读室', icon='dot', accent=(216, 164, 72, 255))
toast('T_HudToastBlocked.png', 480, 64, '这里放不下，换个空地再试', icon='warn', accent=(214, 140, 50, 255))
toast('T_HudToastAim.png', 480, 64, '对准坐垫再按 E', icon='dot')

# ---------------------------------------------------------------- 鼠标释放条
w, h = 760, 64
im, d = shadow_pill(w, h, 30, fill=(38, 30, 52, 214), border=(255, 255, 255, 40), glow=False)
f = font(FONT_REG, 17)
text_center(d, (w / 2) * SS, (h / 2 - 2) * SS, '鼠标已释放  ·  点击画面或按 Esc 回到漫游', f, (255, 255, 255, 245))
save(im, 'T_HudEsc.png', w, h)

# ---------------------------------------------------------------- 小键帽（底部操作说明）
print('UI done ->', os.path.abspath(OUT))
