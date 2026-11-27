"""零食售货机：放在便利店门外右侧的人行道上。单位为米，Z 向上，正面朝 -Y（街道）。

节点命名约定（供 viewer.js 驱动交互动画，GLTFLoader 会把空格改成下划线）：
  14 Vending Machine/Slots/Item A1..E3     可出货的商品（A=最上排，列 1..3）
  14 Vending Machine/Coils/Coil A1..E3     弹簧螺旋，出货时转动
  14 Vending Machine/Keypad/Button A1..E3  货道按钮，位置与货道一一对应
  14 Vending Machine/Pickup Flap/*         取货口翻板（底边为铰链）
  14 Vending Machine/Control/LED Screen    LED 屏位置（查看器在其前方叠加动态画布）
  14 Vending Machine/Header/Sign Panel     顶部灯箱位置（同上，画布绘制中文招牌）
  14 Vending Machine/Control/Coin Slot     投币口
"""
from math import cos, sin, tau
import numpy as np
import interior

ROOT = '14 Vending Machine'
CX, CY, Z0 = 4.85, -0.72, 0.03          # 机身中心 x/y 与人行道面高度
W, D = 1.00, 0.80
YF = CY - D / 2                          # 正面 y
YB = CY + D / 2                          # 背面 y
WIN_X = CX - 0.11                        # 展示窗中心 x
COL_X = (WIN_X - 0.19, WIN_X, WIN_X + 0.19)
CTRL_X = CX + 0.35                       # 操作栏中心 x
ROWS = 'ABCDE'
ROW_TOP = 1.60                           # 展示窗上沿
ROW_H = 0.22
COIL_R = 0.045                           # viewer.js 里转动弹簧时使用同一个半径

KINDS = (('bottle', 'bottle', 'bottle'),
         ('can', 'can', 'can'),
         ('pouch', 'pouch', 'pouch'),
         ('box', 'box', 'box'),
         ('pouch', 'box', 'pouch'))
BASES = (('green', 'lemon', 'teal'), ('orange', 'pink', 'blue'), ('cream', 'coral', 'lemon'),
         ('red', 'teal', 'pink'), ('blue', 'lemon', 'orange'))
BANDS = (('cream', 'orange', 'cream'), ('navy', 'cream', 'navy'), ('red', 'teal', 'orange'),
         ('cream', 'cream', 'navy'), ('cream', 'red', 'cream'))
SIZES = {'bottle': (0.185, 0.080), 'can': (0.125, 0.074), 'pouch': (0.170, 0.104), 'box': (0.165, 0.108)}
BUTTON_MATS = ('orange', 'lemon', 'green', 'blue', 'pink')


def shelf_top(row):
    return ROW_TOP - (row + 1) * ROW_H + 0.02


def build(s):
    b, c, r = s.box, s.cyl, s.rod
    R = ROOT

    # ---- 机身 ----
    b(R + '/Cabinet/Plinth', (CX, CY, Z0 + .05), (W - .02, D - .02, .10), 'dark')
    for sx in (-1, 1):
        x = CX + sx * (W / 2 - .025)
        b(R + '/Cabinet/Side Wall', (x, CY, .89), (.05, D, 1.52), 'teal')
        b(R + '/Cabinet/Wood Panel', (CX + sx * (W / 2 + .007), CY, .80), (.014, D - .22, 1.10), 'walnut')
        b(R + '/Cabinet/Brass Trim', (CX + sx * (W / 2 - .012), YF + .008, .89), (.024, .016, 1.52), 'brass')
        b(R + '/Cabinet/Inner Liner', (CX + sx * (W / 2 - .056), CY, 1.05), (.006, D - .06, 1.10), 'oak')
    b(R + '/Cabinet/Back Wall', (CX, YB - .015, .89), (W - .10, .03, 1.52), 'oak')

    # ---- 顶部灯箱 ----
    b(R + '/Header/Box', (CX, CY, 1.80), (W, D, .30), 'teal')
    b(R + '/Header/Cap', (CX, CY, 1.9675), (W + .03, D + .03, .035), 'walnut')
    b(R + '/Header/Sign Panel', (CX, YF - .004, 1.80), (W - .12, .016, .21), 'black')
    for dz in (-.118, .118):
        b(R + '/Header/Brass Frame', (CX, YF - .006, 1.80 + dz), (W - .09, .020, .014), 'brass')
    for sx in (-1, 1):
        b(R + '/Header/Brass Frame', (CX + sx * (W / 2 - .045), YF - .006, 1.80), (.014, .020, .222), 'brass')

    # ---- 正面面板、展示窗 ----
    b(R + '/Front/Frame', (CX, YF + .012, 1.625), (W - .10, .024, .05), 'cream')       # 上横档
    b(R + '/Front/Frame', (CX - .435, YF + .012, 1.05), (.03, .024, 1.10), 'cream')     # 左立柱
    b(R + '/Front/Frame', (CX + .225, YF + .012, 1.05), (.05, .024, 1.10), 'cream')     # 中立柱
    b(R + '/Front/Rail', (WIN_X, YF + .012, .475), (.62, .024, .05), 'cream')           # 窗下横档
    b(R + '/Front/Control Plate', (CTRL_X, YF + .011, 1.05), (.20, .022, 1.10), 'cream')
    for x, w in ((CX - .435, .03), (CX + .225, .05), (CTRL_X, .20)):                       # 取货口一侧的下部面板
        b(R + '/Front/Lower Panel', (x, YF + .011, .30), (w, .022, .30), 'cream')
    b(R + '/Window/Glass', (WIN_X, YF + .004, 1.05), (.62, .008, 1.10), 'glass')
    b(R + '/Window/LED Strip', (WIN_X, YF + .06, 1.585), (.58, .012, .018), 'warm')

    # ---- 货道：层板、价签、弹簧、商品 ----
    for ri in range(5):
        zs = shelf_top(ri)
        b(R + '/Slots/Shelf Plate', (WIN_X, YF + .26, zs - .006), (.60, .28, .012), 'cart')
        for ci in range(3):
            x = COL_X[ci]
            name = f'{ROWS[ri]}{ci + 1}'
            interior.front(s, R + '/Slots/Price Cards', x, YF + .118, zs - .022, .06, .02, 'paper')
            # 弹簧：1.5 圈、5 段折线螺旋，轴线沿 Y，viewer.js 绕轴线转动
            pts = []
            for k in range(6):
                t = tau * 1.5 * k / 5
                pts.append((x + COIL_R * cos(t), YF + .15 + .22 * k / 5, zs + .026 + COIL_R * sin(t)))
            for a, bb in zip(pts[:-1], pts[1:]):
                r(R + f'/Coils/Coil {name}', a, bb, .004, 'steel', sides=3)
            kind = KINDS[ri][ci]
            h, w = SIZES[kind]
            interior.product(s, R + f'/Slots/Item {name}', x, YF + .26, zs + .006, h, w, kind, BASES[ri][ci], BANDS[ri][ci])

    # ---- 取货口：顶板（后部留出落货口）、托盘、翻板 ----
    b(R + '/Bay/Top', (WIN_X, YF + .19, .45), (.62, .38, .02), 'black')
    b(R + '/Bay/Back', (WIN_X, YF + .57, .30), (.58, .02, .28), 'black')
    for sx in (-1, 1):
        b(R + '/Bay/Side', (WIN_X + sx * .30, YF + .30, .30), (.02, .56, .28), 'black')
    b(R + '/Bay/Tray', (WIN_X, YF + .30, .158), (.58, .54, .016), 'steel')
    b(R + '/Bay/Hinge', (WIN_X, YF + .012, .150), (.58, .016, .016), 'brass')
    b(R + '/Pickup Flap/Panel', (WIN_X, YF + .008, .295), (.56, .012, .29), 'glass_mark')
    b(R + '/Pickup Flap/Handle', (WIN_X, YF - .004, .415), (.12, .014, .014), 'brass')

    # ---- 操作栏：LED、货道按钮、投币口、退币口、读卡器 ----
    yp = YF                                  # 操作面板正面（向街道一侧为 -Y）
    b(R + '/Control/LED Bezel', (CTRL_X, yp - .005, 1.50), (.175, .010, .090), 'dark')
    b(R + '/Control/LED Screen', (CTRL_X, yp - .012, 1.50), (.155, .012, .070), 'black')
    for ri in range(5):
        for ci in range(3):
            b(R + f'/Keypad/Button {ROWS[ri]}{ci + 1}', (CTRL_X + (ci - 1) * .052, yp - .007, 1.33 - ri * .062),
              (.040, .014, .040), BUTTON_MATS[ri])
    b(R + '/Control/Coin Slot/Plate', (CTRL_X, yp - .006, .92), (.085, .012, .070), 'dark')
    b(R + '/Control/Coin Slot/Slit', (CTRL_X, yp - .0125, .93), (.050, .006, .008), 'black')
    b(R + '/Control/Coin Slot/Bezel', (CTRL_X, yp - .0125, .90), (.060, .006, .006), 'brass')
    c(R + '/Control/Coin Return/Button', (CTRL_X, yp - .007, .83), .018, .014, 'steel', sides=8, axis='y')
    b(R + '/Control/Coin Return/Cup', (CTRL_X, yp - .010, .75), (.070, .020, .032), 'dark')
    b(R + '/Control/Card Reader/Body', (CTRL_X, yp - .009, .62), (.120, .018, .070), 'black')
    b(R + '/Control/Card Reader/Light', (CTRL_X, yp - .019, .645), (.060, .004, .008), 'cyan')
    b(R + '/Control/Restock Button', (CTRL_X, yp - .012, .535), (.042, .018, .034), 'orange')
