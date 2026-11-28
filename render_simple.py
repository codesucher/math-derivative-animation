#!/usr/bin/env python3
from PIL import Image, ImageDraw, ImageFont
import math
import os
import subprocess

W, H = 1280, 720
MAIN_W = int(W * 0.6)
DERIV_W = W - MAIN_W
X_MIN, X_MAX = -3.5, 3.5
Y_MIN, Y_MAX = -2.5, 2.5
DX_MIN, DX_MAX = -3.5, 3.5
DY_MIN, DY_MAX = -1.5, 8.5

BG = (13, 17, 23)
GRID = (35, 48, 61)
AXIS = (72, 84, 96)
FG = (230, 237, 243)
MUTED = (139, 148, 158)
FN_COLOR = (78, 201, 176)
TANGENT_COLOR = (247, 129, 102)
SECANT_COLOR = (88, 166, 255)
POINT_COLOR = (163, 113, 247)
PROGRESS_COLOR = (88, 166, 255)

def mx(x): return int((x - X_MIN) / (X_MAX - X_MIN) * MAIN_W)
def my(y): return int(H - (y - Y_MIN) / (Y_MAX - Y_MIN) * H)
def dmx(x): return int(MAIN_W + (x - DX_MIN) / (DX_MAX - DX_MIN) * DERIV_W)
def dmy(y): return int(H - (y - DY_MIN) / (DY_MAX - DY_MIN) * H)

def f(x): return x * x * x / 3 - x
def fp(x): return x * x - 1

def ease(t):
    if t < 0.5: return 4 * t * t * t
    return 1 - pow(-2 * t + 2, 3) / 2

try:
    font_title = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 22, index=0)
    font_label = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 13, index=0)
    font_mono = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 13, index=0)
    font_legend = ImageFont.truetype("/System/Library/Fonts/PingFang.ttc", 12, index=0)
except:
    font_title = ImageFont.load_default()
    font_label = ImageFont.load_default()
    font_mono = ImageFont.load_default()
    font_legend = ImageFont.load_default()

def draw_grid(draw, width, x_min, x_max, y_min, y_max, x_to_px, y_to_px, color=GRID):
    for i in range(int(x_min), int(x_max) + 1):
        x = x_to_px(i)
        draw.line([(x, 0), (x, H)], fill=color, width=1)
    for i in range(int(y_min), int(y_max) + 1):
        y = y_to_px(i)
        draw.line([(0, y), (width, y)], fill=color, width=1)

def draw_axes(draw, x_to_px, y_to_px, x_range, y_range, offset_x=0, area_width=MAIN_W):
    zx, zy = x_to_px(0), y_to_px(0)
    draw.line([(offset_x, zy), (offset_x + area_width, zy)], fill=AXIS, width=2)
    draw.line([(zx, 0), (zx, H)], fill=AXIS, width=2)
    draw.polygon([(offset_x + area_width - 10, zy), (offset_x + area_width, zy), (offset_x + area_width - 6, zy - 4), (offset_x + area_width - 6, zy + 4)], fill=AXIS)
    draw.polygon([(zx, 10), (zx, 0), (zx - 4, 6), (zx + 4, 6)], fill=AXIS)
    for i in range(int(x_range[0]), int(x_range[1]) + 1):
        if i != 0:
            draw.text((x_to_px(i), zy + 18), str(i), fill=MUTED, font=font_label, anchor="mm")
    for i in range(int(y_range[0]), int(y_range[1]) + 1):
        if i != 0:
            draw.text((zx - 8 + offset_x, y_to_px(i) + 4), str(i), fill=MUTED, font=font_label, anchor="rm")

def draw_function(draw, x_to_px, y_to_px, func, color, width_px=3):
    pts = []
    for i in range(401):
        x = X_MIN + (X_MAX - X_MIN) * i / 400
        y = func(x)
        pts.append((x_to_px(x), y_to_px(y)))
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i+1]], fill=color, width=width_px, joint="curve")

def draw_dashed_line(draw, pts, color, width=1, dash=(6, 4)):
    dash_on, dash_off = dash
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i+1]
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist < 1: continue
        segments = int(dist / (dash_on + dash_off)) + 1
        for s in range(segments):
            t1 = s / segments
            t2 = min((s + dash_on / (dash_on + dash_off)) / segments, 1)
            if t1 >= t2: break
            sx1 = x1 + (x2 - x1) * t1
            sy1 = y1 + (y2 - y1) * t1
            sx2 = x1 + (x2 - x1) * t2
            sy2 = y1 + (y2 - y1) * t2
            draw.line([(sx1, sy1), (sx2, sy2)], fill=color, width=width)

def render_frame(frame_idx, total_frames, output_dir):
    img = Image.new('RGB', (W, H), BG)
    draw = ImageDraw.Draw(img, 'RGBA')

    t = frame_idx / (total_frames - 1) * 2
    if t < 1:
        x = -3 + 6 * ease(t)
        dx = max(0.05, 1 * (1 - t * 0.95))
        show_secant = True
    else:
        rt = t - 1
        x = 3 - 6 * ease(rt)
        dx = 0.05
        show_secant = False

    state = {'x': x, 'dx': dx, 'show_secant': show_secant}

    trace_points = []
    steps = int(t * 300)
    for i in range(steps + 1):
        tt = i / 300
        if tt < 1: xx = -3 + 6 * ease(tt)
        else: xx = 3 - 6 * ease(tt - 1)
        trace_points.append((xx, fp(xx)))

    draw_grid(draw, MAIN_W, X_MIN, X_MAX, Y_MIN, Y_MAX, mx, my)
    draw_axes(draw, mx, my, (X_MIN, X_MAX), (Y_MIN, Y_MAX), offset_x=0, area_width=MAIN_W)
    draw_function(draw, mx, my, f, FN_COLOR, 3)
    draw_function(draw, mx, my, fp, (*POINT_COLOR, 76), 1)

    if state['show_secant'] and abs(state['dx']) > 0.01:
        x0, y0 = state['x'], f(state['x'])
        x1 = x0 + state['dx']
        y1 = f(x1)
        secant_slope = (y1 - y0) / state['dx']
        extend = 1.5
        ex0 = x0 - extend * abs(state['dx'])
        ex1 = x1 + extend * abs(state['dx'])
        ey0 = y0 + (ex0 - x0) * secant_slope
        ey1 = y1 + (ex1 - x1) * secant_slope
        draw.line([(mx(ex0), my(ey0)), (mx(ex1), my(ey1))], fill=SECANT_COLOR, width=2)
        for px, py in [(x0, y0), (x1, y1)]:
            px, py = mx(px), my(py)
            draw.ellipse([px-5, py-5, px+5, py+5], fill=SECANT_COLOR)
            draw.ellipse([px-10, py-10, px+10, py+10], fill=(*SECANT_COLOR, 50))

    x0, y0 = state['x'], f(state['x'])
    slope = fp(x0)
    tl = 2.5
    tx0, tx1 = x0 - tl, x0 + tl
    ty0, ty1 = y0 + (tx0 - x0) * slope, y0 + (tx1 - x0) * slope
    draw.line([(mx(tx0), my(ty0)), (mx(tx1), my(ty1))], fill=TANGENT_COLOR, width=3, joint="curve")

    px0, py0 = mx(x0), my(y0)
    draw.ellipse([px0-7, py0-7, px0+7, py0+7], fill=POINT_COLOR)

    zx, zy = mx(0), my(0)
    draw.line([(px0, py0), (px0, zy)], fill=(*POINT_COLOR, 100), width=1)
    draw.line([(zx, py0), (px0, py0)], fill=(*POINT_COLOR, 100), width=1)

    draw.text((mx(x0 + 0.5), my(y0 + 0.5)), f'斜率 = {slope:.2f}', fill=TANGENT_COLOR, font=font_mono)
    if state['show_secant'] and abs(state['dx']) > 0.01:
        secant_slope = (f(x0 + state['dx']) - y0) / state['dx']
        draw.text((mx(x0 + 0.5), my(y0 + 0.5) + 20), f'割线斜率 = {secant_slope:.2f}', fill=SECANT_COLOR, font=font_mono)

    draw_grid(draw, DERIV_W, DX_MIN, DX_MAX, DY_MIN, DY_MAX, lambda x: dmx(x) - MAIN_W, dmy, GRID)
    draw_axes(draw, lambda x: dmx(x), dmy, (DX_MIN, DX_MAX), (DY_MIN, DY_MAX), offset_x=MAIN_W, area_width=DERIV_W)

    if len(trace_points) > 1:
        for i in range(len(trace_points) - 1):
            x0, y0 = trace_points[i]
            x1, y1 = trace_points[i+1]
            draw.line([(dmx(x0), dmy(y0)), (dmx(x1), dmy(y1))], fill=POINT_COLOR, width=3, joint="curve")

    pts = []
    for i in range(201):
        x = DX_MIN + (DX_MAX - DX_MIN) * i / 200
        y = fp(x)
        pts.append((dmx(x), dmy(y)))
    draw_dashed_line(draw, pts, (*POINT_COLOR, 76), 1)

    cx, cy = dmx(state['x']), dmy(fp(state['x']))
    draw.ellipse([cx-8, cy-8, cx+8, cy+8], fill=POINT_COLOR)

    dzx, dzy = dmx(0), dmy(0)
    draw.line([(cx, cy), (cx, dzy)], fill=(*POINT_COLOR, 100), width=1)
    draw.line([(MAIN_W, cy), (cx, cy)], fill=(*POINT_COLOR, 100), width=1)

    draw.text((cx + 12, cy - 12), f"f'({state['x']:.2f}) = {fp(state['x']):.2f}", fill=POINT_COLOR, font=font_mono)

    legend_items = [
        (FN_COLOR, '函数 f(x) = x³/3 − x', False),
        (TANGENT_COLOR, '切线', False),
        (SECANT_COLOR, '割线 (Δx → 0)', False),
        (POINT_COLOR, '切点 / 导函数', False),
        ((*MUTED, 180), '导函数 f\'(x) = x² − 1', True),
    ]
    y_start = H - 110
    for i, (color, label, dashed) in enumerate(legend_items):
        y = y_start + i * 22
        if dashed:
            draw_dashed_line(draw, [(20, y), (50, y)], color, 2, (6, 4))
        else:
            draw.line([(20, y), (50, y)], fill=color, width=3, joint="curve")
        draw.text((60, y), label, fill=FG, font=font_legend)

    progress = frame_idx / (total_frames - 1)
    draw.rectangle([50, H - 30, 50 + int((W - 100) * progress), H - 26], fill=PROGRESS_COLOR)
    draw.rectangle([50, H - 30, W - 50, H - 26], outline=GRID, width=1)

    draw.text((W//2, 40), '导数的几何意义 — 切线斜率 · 极限过程 · 导函数图像', fill=(88, 166, 255), font=font_title, anchor="mm")

    png_path = os.path.join(output_dir, f'frame_{frame_idx:04d}.png')
    img.save(png_path, 'PNG')
    return png_path

def main():
    output_dir = '/private/tmp/test/frames'
    os.makedirs(output_dir, exist_ok=True)

    total_frames = 120
    print(f'渲染 {total_frames} 帧...')

    for i in range(total_frames):
        if i % 20 == 0:
            print(f'  帧 {i+1}/{total_frames}')
        render_frame(i, total_frames, output_dir)

    print('帧序列生成完成，合成视频...')
    result = subprocess.run([
        '/opt/homebrew/bin/ffmpeg', '-y', '-framerate', '30', '-i',
        os.path.join(output_dir, 'frame_%04d.png'),
        '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-crf', '18', '-preset', 'medium',
        '/private/tmp/test/derivative-animation.mp4'
    ], capture_output=True, text=True)

    if result.returncode == 0:
        print('✅ 视频生成成功')
        size = os.path.getsize('/private/tmp/test/derivative-animation.mp4')
        print(f'文件大小: {size/1024/1024:.1f} MB')
    else:
        print('❌ ffmpeg 失败:', result.stderr)

if __name__ == '__main__':
    main()