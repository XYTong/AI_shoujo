# 猫猫（Gemini 娘）的总设置
NAME='Gemini 猫猫'; FILE='Gemini'      # 显示的名字；导出的文件名
CX,GZ=485.4,1597.0      # 主图上的中线和鞋底（像素；主图按 1 像素 = 1 毫米对待）
EY=253.0                # 主图上眼睛中心的高度
IMAGE=(970,1618)        # 主图的宽高
HEAD_SCALE=1.           # 头的大小：头高（头顶到下巴）÷ 220.8
SOLE=48.               # 鞋底厚
ART='../../../art'      # 原画和分层图（不在 git 里）
BASELINE='../../../export'; BASELINE_TEX='../../../textures'      # 已验收的成品，回归时逐字节对比（没有这两个文件夹就跳过）
COPYRIGHT='CC BY-NC-SA 4.0; character: ZipZipPipe; reference: ai-chan-sheets'
