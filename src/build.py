#!/usr/bin/env python3
"""src/game_template.html に画像データを埋め込んで、完成品のHTMLを作る（Python標準だけで動く）。

  python3 src/build.py

//__SPRITES__ → src/sprites_base.js の中身（元ゲームのスプライト：sun, pea, wall）
//__NSPR__    → src/sprites_new.js の中身（NSPR・PRJ、敵を入れたら ZSPR も）
"""
from pathlib import Path

SRC = Path(__file__).resolve().parent
OUT = SRC.parent / "メカ植物 vs ミームゾンビ 放置ガチャ.html"


def main():
    html = (SRC / "game_template.html").read_text(encoding="utf-8")
    for mark, name in (("//__SPRITES__", "sprites_base.js"), ("//__NSPR__", "sprites_new.js")):
        if html.count(mark) != 1:
            raise SystemExit(f"{mark} がテンプレートに1つだけ必要です")
        html = html.replace(mark, (SRC / name).read_text(encoding="utf-8").strip())
    OUT.write_text(html, encoding="utf-8")
    print(f"作成: {OUT.name}（{OUT.stat().st_size // 1024} KB）")


if __name__ == "__main__":
    main()
