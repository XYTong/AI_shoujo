# 脸的贴图做好以后（prep/hair.py 会把发影画上去）才能做
from paint.common import *; from paint.parts import eyepatch
I=np.array(Image.open(T+'脸_皮肤_带影.png').convert('RGB')); Image.fromarray(eyepatch(I).clip(0,255).astype(np.uint8)).save(T+'脸_遮眼.png')
