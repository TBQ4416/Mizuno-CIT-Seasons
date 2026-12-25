"""Shared 90-bar theatre clock. One beat lasts 8 Bedrock ticks."""
BPM = 150
BAR = 4 * 60 / BPM
TOTAL_BARS = 90
SECONDS = round(TOTAL_BARS * BAR)
TICKS = SECONDS * 20
CUES = (14, 38, 62)
CLOCK, CHAPEL, TREE, BOW = (round(bar * BAR * 20) for bar in (*CUES, TOTAL_BARS-4))
