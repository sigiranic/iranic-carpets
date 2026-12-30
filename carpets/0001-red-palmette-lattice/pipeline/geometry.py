"""Where the pattern sits in the photo, in photo pixels. Read off by eye with a grid overlay."""
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parents[1]))
from carpetkit.fuse import load_lab

PHOTO = HERE / 'original' / 'photo.png'
WORK = HERE / 'pipeline' / 'work'
WORK.mkdir(exist_ok=True)
lab = load_lab(PHOTO)

F=np.float32([[(304,309),(683,309),(1071,309)],[(300,677),(686,679),(1082,678)],[(301,1004),(692,1004),(1084,1004)],[(302,1356),(704,1355),(1092,1355)],[(308,1748),(712,1742),(1100,1740)]])
# Side borders: (position along, outer edge, inner edge). Even entries are
# boundaries between two flowers, odd entries are flower centres.
L=[(242,52,252),(367,52,250),(500,50,247),(640,49,245),(770,48,243),(905,46,241),(1023,45,241),(1148,45,243),(1303,46,244),(1435,46,246),(1575,46,247),(1742,46,250),(1838,46,252)]
R=[(245,1318,1126),(380,1320,1128),(525,1320,1129),(662,1320,1130),(780,1318,1131),(910,1316,1131),(1020,1316,1131),(1158,1318,1133),(1305,1318,1134),(1437,1318,1136),(1565,1318,1140),(1727,1316,1146),(1835,1314,1148)]
T=[(257,66,249),(388,63,249),(533,60,249),(680,60,248),(835,53,248),(985,51,248),(1120,50,249)]
B=[(260,2000,1813),(408,2003,1808),(557,2003,1804),(712,1998,1802),(862,1999,1801),(1021,1998,1801),(1143,1998,1801)]
