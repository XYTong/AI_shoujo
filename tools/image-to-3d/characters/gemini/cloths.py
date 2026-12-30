# 猫猫衣服的布料材质
from lib import *
NL=look.CLOTH_LINE
def navy(): return toon('布_藏青',TEX+'布_藏青.png',shade='a79bd0',edge=.02,soft=.07)
def white(): return toon('布_白',TEX+'布_白.png',shade='cfc0e4',edge=-.02,soft=.09,mid='f6dcf0')
def purple(): return toon('布_紫',TEX+'布_紫.png',shade='b7a0dc',edge=0,soft=.08)
def lilac(): return toon('布_淡紫',TEX+'布_淡紫.png',shade='bfa9dd',edge=0,soft=.08)
def lining(): return toon('布_里衬',TEX+'布_里衬.png',shade='b3a4e0',edge=-.1,soft=.2)
def coat(): return toon('布_衣片',TEX+'布_衣片.png',shade='b3a6d8',edge=-.02,soft=.08)
