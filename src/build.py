# ゲームHTMLを組み立てる: python3 src/build.py
# game_template.html の //__SPRITES__ と //__NSPR__ を、スプライトのJSで置き換えて出力する。
import os
here=os.path.dirname(os.path.abspath(__file__))
rd=lambda f:open(os.path.join(here,f),encoding='utf-8').read()
t=rd('game_template.html')
assert '//__SPRITES__' in t and '//__NSPR__' in t
t=t.replace('//__SPRITES__',rd('sprites_base.js').rstrip('\n')).replace('//__NSPR__',rd('sprites_new.js').rstrip('\n'))
out=os.path.join(here,'..','メカ植物 vs ミームゾンビ 放置ガチャ.html')
open(out,'w',encoding='utf-8').write(t)
print('built',os.path.normpath(out),len(t),'bytes')
