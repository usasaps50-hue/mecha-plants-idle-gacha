# スプライトシート（1536x1024・4列・背景透明）を、ゲーム用のシートに変換して sprites_new.js に登録する。
#   植物：4列x2行（待機・攻撃）→ NSPR[キー]
#   敵（--enemy）：4列x3行（歩き・家を攻撃・やられ）→ ZSPR[キー]
# 必要: pip install pillow numpy
#
# 使い方の例:
#   python3 src/tools/slice_sheet.py src/art/chomp.webp chomp --rows 0,340 --cellh 340
#   python3 src/tools/slice_sheet.py src/art/bomb.webp bomb --rows 0,340 --cellh 340 --frames 0,1,2,3,4,5,6,6
#   python3 src/tools/slice_sheet.py src/art/ice.webp ice --rows 0,302 --cellh 300 --proj 492,885,670,1024:0.45:ice
#   まず --scan で行・列の位置を調べるとよい:
#   python3 src/tools/slice_sheet.py src/art/zombie.webp x --scan
#   敵の例（キーは z_norm / z_dash / z_tank / z_boss）:
#   python3 src/tools/slice_sheet.py src/art/z_norm.webp z_norm --enemy --rows 0,340,680 --cellh 340
#
# --rows   : 使う行の上端Y（植物は2つ、--enemy は3つ）。足元の高さが揃うように選ぶ
# --cellh  : 1マスの高さ（元画像のピクセル）
# --frames : コマの並び。0-3=1行目の1-4列、4-7=2行目、8-11=3行目。省略時 植物0..7、敵0..11
# --clean N: アルファがN未満のうすいモヤを消す（ChatGPTの絵の背景がうっすら曇っているとき。例 --clean 70）
# --enemy  : 敵として登録（3行、ZSPR に入る）。右向きの絵なら --flip も付ける
# --proj   : 弾などの追加画像。x0,y0,x1,y1:縮小率:名前 （PRJ[名前] に入る。複数指定可）
import sys, json, base64, io, os, argparse
import numpy as np
from PIL import Image

here = os.path.dirname(os.path.abspath(__file__))
JS = os.path.join(here, '..', 'sprites_new.js')

def b64(im, q=82):
    b = io.BytesIO(); im.save(b, 'WEBP', quality=q, method=6)
    return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()

def bands(mask, axis, minlen=8):
    v = mask.sum(axis=axis); out = []; on = False
    for i, x in enumerate(v):
        if x > 2 and not on: on = True; s = i
        elif x <= 2 and on:
            on = False
            if i - s > minlen: out.append((s, i))
    if on: out.append((s, len(v)))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('image'); ap.add_argument('key')
    ap.add_argument('--rows', default='0,340'); ap.add_argument('--cellh', type=int, default=340)
    ap.add_argument('--frames', default=None); ap.add_argument('--scale', type=float, default=0.6)
    ap.add_argument('--proj', action='append', default=[]); ap.add_argument('--scan', action='store_true')
    ap.add_argument('--enemy', action='store_true'); ap.add_argument('--clean', type=int, default=0); ap.add_argument('--flip', action='store_true')
    a = ap.parse_args()
    im = Image.open(a.image).convert('RGBA')
    if a.clean:
        arr = np.asarray(im).copy(); al = arr[:, :, 3].astype(float)
        lo = a.clean * .6  # lo未満は0、lo〜cleanはなめらかに、clean以上はそのまま
        arr[:, :, 3] = np.where(al < lo, 0, np.where(al < a.clean, (al - lo) / (a.clean - lo) * a.clean, al)).astype(np.uint8)
        im = Image.fromarray(arr)
    alpha = np.asarray(im)[:, :, 3] > 60
    if a.scan:
        print('size', im.size)
        for y0, y1 in bands(alpha, 1):
            print('row', (y0, y1), 'cols', bands(alpha[y0:y1], 0, 6))
        return
    nr = 3 if a.enemy else 2
    cw = im.width // 4; ch = a.cellh; rows = [int(x) for x in a.rows.split(',')]
    if len(rows) != nr: sys.exit(f'--rows には {nr} つの値が必要です')
    frames = [int(x) for x in a.frames.split(',')] if a.frames else list(range(nr * 4))
    if len(frames) != nr * 4: sys.exit(f'--frames には {nr * 4} コマ必要です')
    W, H = round(cw * a.scale), round(ch * a.scale)
    out = Image.new('RGBA', (W * 4, H * nr), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        c, y = f % 4, rows[f // 4]
        cell = im.crop((c * cw, y, c * cw + cw, y + ch)).resize((W, H), Image.LANCZOS)
        out.paste(cell, ((i % 4) * W, (i // 4) * H))
    out.save(os.path.join(here, 'preview_' + a.key + '.png'))
    src = open(JS).read()
    S = json.loads(src.split('const NSPR=')[1].split(',PRJ=')[0])
    rest = src.split(',PRJ=')[1].rstrip().rstrip(';')
    P, Z = (json.loads(rest.split(',ZSPR=')[0]), json.loads(rest.split(',ZSPR=')[1])) if ',ZSPR=' in rest else (json.loads(rest), {})
    if a.enemy:
        Z[a.key] = {'u': b64(out), 'w': W, 'h': H}
        if a.flip: Z[a.key]['flip'] = 1
    else:
        S[a.key] = {'u': b64(out), 'w': W, 'h': H, 'dw': round(119.3 * W / 221, 1)}
    for p in a.proj:
        box, sc, name = p.split(':'); x0, y0, x1, y1 = map(int, box.split(','))
        c = im.crop((x0, y0, x1, y1)); m = np.asarray(c)[:, :, 3] > 20
        ys = np.where(m.any(1))[0]; xs = np.where(m.any(0))[0]
        c = c.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
        c = c.resize((max(1, round(c.width * float(sc))), max(1, round(c.height * float(sc)))), Image.LANCZOS)
        P[name] = {'u': b64(c, 88), 'w': c.width, 'h': c.height}
    open(JS, 'w').write('const NSPR=' + json.dumps(S) + ',PRJ=' + json.dumps(P) + (',ZSPR=' + json.dumps(Z) if Z else '') + ';')
    print('registered', a.key, (W, H), 'preview:', 'preview_' + a.key + '.png')

main()
