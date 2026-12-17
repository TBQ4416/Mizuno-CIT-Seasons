"""Original instrumental miniatures for the nine routes beyond the tree."""
from typing import NamedTuple


class Tune(NamedTuple):
    slug: str
    title: str
    description: str
    tonic: int       # MIDI key of degree 1
    tempo: int       # quarter notes per minute
    meter: int       # eighths per bar
    soloists: str    # theme, answer, bridge, return
    chords: str      # four-bar prelude and postlude
    themes: str      # three eight-bar stanzas, each chord followed by scale degrees


# 1..7 are diatonic, 8..B continue above, e f g are sol la ti below.
# A dash holds a note. A dot leaves a rest. Stanza one returns after the bridge.

# Woven 6/8 figures with the first beat left open to the harp.
MOSS = """
1:.35-32  6:1--.13  4:6-54-3  5:2--.2g
3:3--532  4:1-46-8  2:6-42-4  5:5---..
4:6--8-6  1:5-3.23  2:4-69-8  3:7-53-.
6:6--5-3  2:4-6.4-  5:27g2-3  1:1---..
3:3--.53  6:1-36-5  4:4-1.6-  1:5---31
2:2--.46  6:8-65-3  2:4-64-2  5:g--.2-
"""

# A three-beat accordion dance with longer, whistled replies from offshore.
TIDE = """
1:5-3--1  5:2--.25  6:6-56-8  3:7---5-
4:6-4--1  1:3-12-3  2:4-6-4-  5:2---..
3:7-5-3-  6:8--.68  4:6-45-6  1:5---.3
2:4-2-6-  5:7--.25  1:3-21-2  1:1---..
6:6--.53  3:5-3-2-  4:1---46  1:5---3-
2:2-46-4  4:1--.14  1:3-5-3-  5:2--.g-
"""

# Light swung eighths, e.g. the pickup at the end of the first bar.
CRUMB = """
1:3--.53.2  6:1---.3-5  2:6--4.2-4  5:5---..2g
3:3-.5-732  6:1---.6-5  2:4-.2-4.6  5:5----...
4:6--.8-6.  3:7---.5-3  2:4--.6-48  1:5---.3-2
6:1-.3--.6  2:4--.2-46  5:5-72--.g  1:1----...
2:2-4-6--.  5:7-.5---2  1:3--.5-.3  6:6--.3-12
4:4--.6-54  3:3--.7-5.  2:6-.4-2-4  5:2----.g2
"""

# Short 3+3+2 gestures. The low reply takes fragments of the woodblock rhythm.
AMBER = """
6:136.3-1.  4:4--6-41.  1:3-25--.3  5:2--5-2g.
6:13.6-8.6  4:4--1.46-  2:6-.42-4.  5:5----...
1:5--3-1.3  4:4--6-4.1  2:2-4.6-4.  5:2----.25
3:7--5-3.5  6:6-8.6-53  4:4--1.4.6  5:5---..g2
2:42.6.4-2  6:1-3.6-3.  4:64.1.4-6  1:5--3--..
2:24.6.9-6  4:8-6.4-1.  5:25.7.5-2  5:g---.2-.
"""

# A D-minor nocturne. Each line of 5/4 takes three steps, then two.
ORBIT = """
6:6---.38-7-  3:5-----3--.  4:4---568-6-  2:9-----6--.
6:8---656-3-  4:4-----1-4-  2:2---.46-4-  3:3------...
4:6---.48-9-  1:A-----8--.  2:9---8-6-4-  6:6-----3--.
4:4---.65-4-  2:2-----4-6-  3:5---7-5-3-  6:6------...
2:4-----2-4-  6:3---.16--.  5:5-----2-5-  1:3----.8--.
4:6---.48--6  2:4-----2-4-  3:3---.57-5-  3:3------...
"""

# Lullaby: open-string guitar, long rests, a higher answer in the middle.
LINEN = """
1:3--2-1  3:5---.3  6:6--5-3  4:4---..
1:3--1-3  2:2---46  5:5--2-g  1:1---..
6:6--3-5  4:8---6-  2:9--8-6  1:5---..
4:4--1-4  6:3---.1  2:2-46-4  5:2---..
3:5---73  6:6---.5  4:4--6-8  3:7---5-
2:6--4-2  1:3---.1  4:4-3-1-  5:g---..
"""

# Two tiny steps to a beat. The wind-up key pauses at each four-bar turn.
WOOL = """
1:3.53.15.  4:6-4.1-4.  1:53.1.35.  5:2---..g2
1:3.53.15.  4:6-86.4-.  5:7.52.75.  1:8---....
4:6-46.81.  2:4-2.6-4.  3:5-37.5.3  6:6---.3.6
2:42.4.69.  4:8-6.4-1.  5:2.52.g2.  1:1---....
6:1-36.8.6  3:75.3.5-.  4:1-46.8.4  1:53.1.3-.
2:2.46.4.2  6:1-36.8.6  2:4.26.4.2  5:5---.2.g
"""

# Broad half-note pulses in a glass chapel. Ascending thirds return inverted.
AZURE = """
1:1---3---5---  4:6-----4---1-  6:3---5---6---  5:5-------.2--
3:3---7---5---  4:6-----4---1-  2:2---6---4---  5:2---------..
4:4---6---8---  1:A-----8---5-  2:9---8---6---  6:8---------..
3:7---5---3---  4:6-----8---6-  5:5---7---9---  1:8---------..
6:6-3-1---3-6-  4:8---4---6---  2:9-6-4---2-4-  5:7-----5---2-
1:3-5-8---5-3-  4:4---6---8---  2:6-4-2---4-6-  5:5---------..
"""

# A gently syncopated guitar pattern leaves room for the electric piano.
DRAFT = """
1:.3-5--32  4:1--.4-6.  2:6-4--.24  5:2----.g2
3:.3-7--53  6:6--.3-1.  2:2-4--.64  5:5----...
4:8--6-4.1  3:3---.5-7  6:8-6--.53  1:5---.3-1
4:4--6-8.6  2:9---.6-4  5:5-2--.7g  1:1----...
3:3--.57-5  6:6-.3--.1  4:4--.68-6  1:5---.31.
2:2--.46-4  3:3-.5--.3  2:4--.69-6  5:7----.52
"""

BOOK = [
    Tune("moss", "冬青上的晨霜", "长笛和竖琴轮流领奏，拨弦间落下几颗清亮的铃音。",
         65, 68, 6, "flute harp clarinet flute", "1425 4251", MOSS),
    Tune("tide", "归港的灯火", "手风琴与哨笛在三拍子里一问一答，吉他轻轻扫弦。",
         55, 74, 6, "reed whistle cello reed", "1565 2161", TIDE),
    Tune("crumb", "糖霜摇摆曲", "单簧管接过颤音琴的旋律，低音提琴和鼓刷踩着摇摆拍。",
         58, 92, 8, "vibes clarinet electric clarinet", "1625 4251", CRUMB),
    Tune("amber", "铜壶与小木槌", "马林巴和低音管轮着敲门，轻快的拨弦落在木槌声之间。",
         63, 85, 8, "marimba bassoon koto marimba", "6415 2641", AMBER),
    Tune("orbit", "北窗夜读", "毡音钢琴弹着五拍子，英国管和弦乐慢慢翻过下一页。",
         65, 92, 10, "felt cor violin felt", "6426 4236", ORBIT),
    Tune("linen", "壁炉旁的摇篮曲", "尼龙弦吉他轻轻摇晃，单簧管与大提琴送来晚安。",
         61, 59, 6, "nylon clarinet flute nylon", "1365 4511", LINEN),
    Tune("wool", "发条小鹿", "八音盒带着短笛和拨弦小步走，雪橇铃偶尔响两下。",
         57, 94, 8, "toy piccolo pluck toy", "1145 4151", WOOL),
    Tune("azure", "蓝窗里的烛光", "柔和的管风琴托住圆号与竖琴，钟声沿着彩窗缓缓散开。",
         60, 112, 12, "horn organ harp horn", "1451 2451", AZURE),
    Tune("draft", "给明天留扇窗", "电钢琴和指弹吉他错落应答，沙锤轻摇，陪你慢慢搭房子。",
         64, 78, 8, "electric nylon vibes electric", "1425 4251", DRAFT),
]
