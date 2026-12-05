"""Build 17 Windows cursor files and the preview. Requires Python and Pillow."""
from __future__ import annotations

import math
import os
import struct
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from ani import animated_cursor
from poses import action_pose, articulate

ROOT = Path(__file__).resolve().parent
ART = ROOT / 'art'
CURSORS = ROOT / 'cursors'
SIZES = (32, 48, 64, 96, 128)
SCALE = 6
SIDE = 48
INK = '#152b44'
PAPER = '#fff9e8'
MINT = '#7ef1df'
GOLD = '#ffe16e'
PINK = '#ff8b9f'
AA = Image.Resampling.LANCZOS

# Order also matches the Windows Cursors\Schemes registry format.
ROLES = [
    ('Arrow', '正常选择', '海绵宝宝', 'sponge', 'arrow', GOLD),
    ('Help', '帮助选择', '大笑鱼', 'laugh', 'help', GOLD),
    ('AppStarting', '后台运行', '派大星', 'patrick', 'background', '#eb9af1'),
    ('Wait', '忙碌', '派大星', 'patrick', 'wait', PINK),
    ('Crosshair', '精确选择', '蓝色居民', 'blue', 'crosshair', MINT),
    ('IBeam', '文本选择', '章鱼哥', 'squid', 'text', MINT),
    ('NWPen', '手写', '瓶中信居民', 'bottle', 'pen', PINK),
    ('No', '不可用', '章鱼哥', 'squid', 'no', '#ff8d74'),
    ('SizeNS', '上下缩放', '蓝色居民', 'blue', 'vertical', GOLD),
    ('SizeWE', '左右缩放', '大笑鱼', 'laugh', 'horizontal', MINT),
    ('SizeNWSE', '左上右下缩放', '派大星', 'patrick', 'nwse', '#eb9af1'),
    ('SizeNESW', '右上左下缩放', '瓶中信居民', 'bottle', 'nesw', PINK),
    ('SizeAll', '移动', '大笑鱼', 'laugh', 'move', MINT),
    ('UpArrow', '候选选择', '海绵宝宝', 'sponge', 'up', GOLD),
    ('Hand', '链接选择', '派大星', 'patrick', 'hand', PINK),
    ('Pin', '位置选择', '蓝色居民', 'blue', 'pin', '#a2c7ff'),
    ('Person', '人员选择', '海绵宝宝', 'sponge', 'person', '#ffc58a'),
]

def points(coords):
    return [(round(x * SCALE), round(y * SCALE)) for x, y in coords]


def rectangle(bounds):
    return tuple(round(value * SCALE) for value in bounds)


def disk(draw, x, y, radius, color):
    draw.ellipse(rectangle((x-radius, y-radius, x+radius, y+radius)), fill=color)


def stroke(draw, vertices, width, color):
    draw.line(points(vertices), fill=color, width=round(width * SCALE), joint='curve')
    for x, y in (vertices[0], vertices[-1]):
        disk(draw, x, y, width / 2, color)


def bordered_shape(draw, vertices, color):
    draw.polygon(points(vertices), fill=color)
    stroke(draw, [*vertices, vertices[0]], 5.2, PAPER)
    stroke(draw, [*vertices, vertices[0]], 2.5, INK)


def character(canvas, name, box, symbol, phase):
    x, y, width, height = box
    pose = action_pose(symbol, phase)
    source = Image.open(ART / f'{name}.png').convert('RGBA')
    source = articulate(source, pose)
    source.thumbnail((width * SCALE, height * SCALE), AA)
    source = source.resize((round(source.width * pose.wide), round(source.height * pose.tall)), AA)
    if pose.angle:
        source = source.rotate(pose.angle, expand=True, resample=Image.Resampling.BICUBIC)
        source = source.crop(source.getbbox())
    x = round((x + width + pose.dx) * SCALE) - source.width
    y = round((y + height + pose.dy) * SCALE) - source.height
    sprite = Image.new('RGBA', canvas.size)
    sprite.alpha_composite(source, (x, y))
    alpha = sprite.getchannel('A').filter(ImageFilter.MaxFilter(11))
    border = Image.new('RGBA', canvas.size, PAPER)
    border.putalpha(alpha)
    canvas.alpha_composite(border)
    canvas.alpha_composite(sprite)


def action_marks(canvas, symbol, phase):
    draw = ImageDraw.Draw(canvas)
    rise = (1 - math.cos(phase)) / 2
    if symbol == 'hand':
        # A small spark at the end of Patrick's high five.
        x, y = 44, 14
        length = 1.2 + 2 * rise
        for dx, dy in [(0, -1), (1, -.3), (.7, .65)]:
            ends = [(x + dx * 2, y + dy * 2), (x + dx * (2 + length), y + dy * (2 + length))]
            stroke(draw, ends, 2.2, PAPER)
            stroke(draw, ends, 1, '#e75d75')
    if symbol == 'pen':
        # Ink grows from the nib without moving the actual writing point.
        trail = [(3.7, 30.7), (6.6, 32.4), (10, 32.3), (13.3, 30.2), (15.5, 30)]
        visible = 2 + min(3, int(4 * rise))
        stroke(draw, trail[:visible], 2.6, PAPER)
        stroke(draw, trail[:visible], 1.2, '#cf4e7b')
    if symbol == 'wait':
        # Tiny bubbles rise beside the jumping character.
        for index in range(2):
            progress = ((phase / math.tau) + index * .55) % 1
            x, y = 43.3 + 2 * index, 19.4 - 10 * progress
            disk(draw, x, y, 1.15, PAPER)
            disk(draw, x, y, .72, '#4aa6af')
    if symbol == 'up':
        for index in range(2):
            x, y = 29 + index * 8, 43.4 - rise * 2
            stroke(draw, [(x, y - 4), (x, y)], 1.5, PAPER)
            stroke(draw, [(x, y - 4), (x, y)], .7, '#bd852b')
    if symbol == 'pin':
        x, y = 14, 35
        radius = 1.6 + 2.7 * rise
        draw.ellipse(rectangle((x-radius, y-1.3, x+radius, y+1.3)), outline=PAPER, width=round(2 * SCALE))
        draw.ellipse(rectangle((x-radius, y-1.3, x+radius, y+1.3)), outline='#4570ad', width=round(SCALE))


def cursor_art(name, symbol, color, phase=0):
    canvas = Image.new('RGBA', (SIDE * SCALE, SIDE * SCALE))
    if symbol == 'arrow':
        character(canvas, name, (12, 6, 32, 37), symbol, phase)
    else:
        character(canvas, name, (12, 8, 32, 34), symbol, phase)
        action_marks(canvas, symbol, phase)
    glyph = Image.new('RGBA', canvas.size)
    draw = ImageDraw.Draw(glyph)
    center = (20, 20)
    hot = center

    if symbol in {'arrow', 'help', 'background'}:
        hot = (4, 4)
        outline = [(4, 4), (5, 28), (11, 22), (16, 31), (21, 28), (16, 20), (24, 19)]
        if symbol != 'arrow':
            outline = [(4, 4), (5, 23), (10, 19), (14, 25), (18, 23), (14, 17), (19, 16)]
        bordered_shape(draw, outline, color)
        if symbol == 'help':
            disk(draw, 21, 30, 8.0, PAPER)
            disk(draw, 21, 30, 6.6, INK)
            stroke(draw, [(18.5, 27), (21, 25.7), (24, 27), (24, 29), (21, 31)], 1.7, PAPER)
            disk(draw, 21, 34, 1, PAPER)
        if symbol == 'background':
            for index, (x, y, radius) in enumerate([(22, 27, 4), (29, 21, 2.8), (21, 18, 2)]):
                y -= 2.5 * (1 - math.cos(phase + index * .6))
                disk(draw, x, y, radius + 1.1, PAPER)
                disk(draw, x, y, radius, INK)
                disk(draw, x, y, radius - 1, color)
    elif symbol == 'hand':
        hot = (14, 4)
        bordered_shape(draw, [(14, 4), (17, 6), (17, 15), (20, 14), (23, 16),
                              (26, 16), (28, 19), (27, 25), (24, 33),
                              (14, 33), (11, 27), (6, 22), (7, 19), (10, 19), (12, 21), (12, 6)], color)
    elif symbol == 'up':
        hot = (17, 4)
        bordered_shape(draw, [(17, 4), (29, 18), (22, 18), (22, 34),
                              (12, 34), (12, 18), (5, 18)], color)
    elif symbol == 'pen':
        hot = (5, 35)
        bordered_shape(draw, [(5, 35), (8, 24), (25, 7), (32, 14), (15, 31)], color)
        stroke(draw, [(8, 24), (15, 31)], 1.5, INK)
        stroke(draw, [(7, 32), (9, 33)], 1.8, INK)
    elif symbol == 'pin':
        hot = (16, 35)
        bordered_shape(draw, [(16, 35), (7, 21), (6, 15), (8, 10), (12, 7),
                              (16, 6), (21, 7), (25, 11), (26, 16), (25, 21)], color)
        disk(draw, 16, 16, 4, INK)
    elif symbol == 'person':
        disk(draw, 16, 13, 8, PAPER)
        disk(draw, 16, 13, 6.5, INK)
        disk(draw, 16, 13, 4.4, color)
        bordered_shape(draw, [(6, 32), (7, 25), (12, 21), (20, 21), (25, 25), (26, 32)], color)
        hot = (16, 23)
    elif symbol in {'wait', 'no'}:
        x, y = center
        disk(draw, x, y, 13.5, PAPER)
        disk(draw, x, y, 12.1, INK)
        disk(draw, x, y, 9.5, MINT if symbol == 'wait' else color)
        disk(draw, x, y, 6.5, INK)
        if symbol == 'no':
            stroke(draw, [(13, 13), (27, 27)], 3.2, color)
        else:
            disk(draw, x + 9 * math.cos(phase), y + 9 * math.sin(phase), 2.7, GOLD)
    else:
        lines = []
        if symbol == 'text':
            lines = [[(20, 7), (20, 33)], [(13, 7), (27, 7)], [(13, 33), (27, 33)]]
        if symbol == 'crosshair':
            lines = [[(20, 6), (20, 14)], [(20, 26), (20, 34)],
                     [(6, 20), (14, 20)], [(26, 20), (34, 20)]]
        axes = {
            'vertical': [math.pi / 2], 'horizontal': [0],
            'nwse': [math.pi / 4], 'nesw': [-math.pi / 4],
            'move': [0, math.pi / 2],
        }
        for angle in axes.get(symbol, []):
            vx, vy = math.cos(angle), math.sin(angle)
            def coordinate(forward, side=0):
                return 20 + forward * vx - side * vy, 20 + forward * vy + side * vx
            lines.append([coordinate(-13), coordinate(13)])
            for sign in (-1, 1):
                lines.append([coordinate(sign * 8, -4.6), coordinate(sign * 13), coordinate(sign * 8, 4.6)])
        for width, tint in [(6.1, PAPER), (4.4, INK), (2.3, color)]:
            for vertices in lines:
                stroke(draw, vertices, width, tint)
        if symbol == 'crosshair':
            disk(draw, *center, 2.2, INK)
            disk(draw, *center, 1.1, PAPER)
    if symbol == 'arrow':
        canvas.alpha_composite(glyph)
    else:
        factor = 0.80
        side = round(SIDE * SCALE * factor)
        canvas.alpha_composite(glyph.resize((side, side), AA), (0, 0))
        hot = tuple(coordinate * factor for coordinate in hot)
    return canvas, hot


def encode_cursor(canvas, hot, sizes=SIZES):
    directory = bytearray(struct.pack('<HHH', 0, 2, len(sizes)))
    payloads = []
    offset = 6 + 16 * len(sizes)
    for size in sizes:
        image = canvas.resize((size, size), AA).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        xor_mask = image.tobytes('raw', 'BGRA')
        and_stride = ((size + 31) // 32) * 4
        and_mask = bytearray(size * and_stride)
        alpha = image.getchannel('A').tobytes()
        for y in range(size):
            for x in range(size):
                if alpha[y * size + x] == 0:
                    and_mask[y * and_stride + x // 8] |= 0x80 >> (x % 8)
        dib = struct.pack('<IiiHHIIiiII', 40, size, 2 * size, 1, 32, 0, len(xor_mask), 0, 0, 0, 0)
        payload = dib + xor_mask + and_mask
        x, y = [round(coordinate * size / SIDE) for coordinate in hot]
        directory.extend(struct.pack('<BBBBHHII', size, size, 0, 0, x, y, len(payload), offset))
        payloads.append(payload)
        offset += len(payload)
    return directory + b''.join(payloads)


def preview(images):
    fonts = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    def font(size, bold=False):
        return ImageFont.truetype(fonts / ('msyhbd.ttc' if bold else 'msyh.ttc'), size)
    board = Image.new('RGBA', (1280, 1036), '#e4f4f1')
    draw = ImageDraw.Draw(board)
    draw.rectangle((0, 0, 1280, 188), fill='#123a48')
    for x, y, r in [(1035, 55, 19), (1110, 116, 30), (1200, 33, 35), (1250, 124, 13), (980, 129, 9)]:
        draw.ellipse((x-r, y-r, x+r, y+r), outline='#397a80', width=2)
    draw.text((48, 37), '比奇堡居民', font=font(55, True), fill='#fff6d6')
    draw.text((50, 116), '动作版 Windows 鼠标指针主题', font=font(23), fill='#a5dedb')
    for index, ((_, state, resident, _, _, _), image) in enumerate(zip(ROLES, images, strict=True)):
        left = 48 + (index % 5) * 239
        top = 218 + (index // 5) * 192
        draw.rounded_rectangle((left, top, left + 220, top + 172), radius=17, fill='#fffdf4')
        draw.rounded_rectangle((left + 13, top + 13, left + 151, top + 107), radius=11, fill='#e1f1f2')
        draw.rounded_rectangle((left + 157, top + 13, left + 207, top + 107), radius=11, fill='#19374b')
        board.alpha_composite(image.resize((82, 82), AA), (left + 42, top + 19))
        board.alpha_composite(image.resize((32, 32), AA), (left + 166, top + 45))
        draw.text((left + 15, top + 114), state, font=font(18, True), fill=INK)
        draw.text((left + 15, top + 140), resident, font=font(13), fill='#442f42')
    board.convert('RGB').save(ROOT / 'preview.png')


DEMO = {
    'Arrow': '海绵宝宝 · 默认指针',
    'Wait': '派大星 · 蹦跳等候',
    'Hand': '派大星 · 举手击掌',
    'IBeam': '章鱼哥 · 探头阅读',
    'NWPen': '瓶中信居民 · 跟着笔尖写',
    'SizeWE': '大笑鱼 · 向两边伸展',
    'SizeNS': '蓝色居民 · 上下拉伸',
    'SizeAll': '大笑鱼 · 摆身游动',
}


def motion_preview(frames, timings):
    fonts = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    title_font = ImageFont.truetype(fonts / 'msyhbd.ttc', 47)
    detail_font = ImageFont.truetype(fonts / 'msyh.ttc', 17)
    role_font = ImageFont.truetype(fonts / 'msyhbd.ttc', 22)
    by_role = {role: title for role, title, *_ in ROLES}
    backdrop = Image.new('RGBA', (1120, 624), '#e4f4f1')
    draw = ImageDraw.Draw(backdrop)
    draw.rectangle((0, 0, 1120, 133), fill='#123a48')
    draw.text((32, 17), '比奇堡居民·动作版', font=title_font, fill='#fff6d6')
    draw.text((35, 88), 'Windows 鼠标指针 • 角色动作随指针状态切换', font=detail_font, fill='#bae6e0')
    for x, y, r in [(922, 81, 24), (992, 45, 12), (1062, 84, 36)]:
        draw.ellipse((x-r, y-r, x+r, y+r), outline='#397a80', width=2)
    positions = {}
    for index, (role, description) in enumerate(DEMO.items()):
        x = 32 + index % 4 * 266
        y = 155 + index // 4 * 226
        positions[role] = (x, y)
        draw.rounded_rectangle((x, y, x + 250, y + 207), radius=15, fill='#fffdf4')
        draw.rounded_rectangle((x+12, y+12, x+173, y+143), radius=12, fill='#dbefef')
        draw.rounded_rectangle((x+180, y+12, x+238, y+143), radius=12, fill='#19374b')
        draw.text((x+14, y+150), by_role[role], font=role_font, fill=INK)
        draw.text((x+14, y+180), description, font=detail_font, fill='#34565d')
    boards = []
    for index in range(len(timings)):
        board = backdrop.copy()
        for role, (x, y) in positions.items():
            sequence = frames[role]
            animation = sequence[index % len(sequence)]
            board.alpha_composite(animation.resize((118, 118), AA), (x+23, y+18))
            board.alpha_composite(animation.resize((40, 40), AA), (x+189, y+56))
        boards.append(board.convert('RGB').quantize(colors=160, method=Image.Quantize.MEDIANCUT))
    boards[0].save(ROOT / 'motion-preview.gif', save_all=True, append_images=boards[1:],
                   duration=[round(1000 * duration / 60) for duration in timings],
                   disposal=2, loop=0, optimize=False)


if __name__ == '__main__':
    CURSORS.mkdir(exist_ok=True)
    phases = [index * math.tau / 8 for index in range(8)]
    timings = [10, 8, 8, 8, 11, 8, 8, 8]
    frames = {}
    installed_files = []
    snapshots = []
    for role, _, _, name, symbol, color in ROLES:
        sequence = [cursor_art(name, symbol, color, phase) for phase in (phases if role != 'Arrow' else [0])]
        frames[role] = [image for image, _ in sequence]
        snapshots.append(sequence[2 if len(sequence) > 1 else 0][0])
        if role == 'Arrow':
            filename = f'{role}.cur'
            content = encode_cursor(*sequence[0])
        else:
            filename = f'{role}.ani'
            content = animated_cursor([encode_cursor(*frame, sizes=SIZES[:-1]) for frame in sequence], timings)
        (CURSORS / filename).write_bytes(content)
        installed_files.append(f'{role}|{filename}')
    (ROOT / 'roles.txt').write_text('\n'.join(installed_files) + '\n', encoding='ascii')
    preview(snapshots)
    motion_preview(frames, timings)
