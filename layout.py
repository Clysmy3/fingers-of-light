# -*- coding: utf-8 -*-
"""排版：把扁平方列表按"每行方数"切分为二维行列表。"""

def wrap(cells, cells_per_line=20):
    """按每行 cells_per_line 方切分，返回 [[方, ...], ...]。"""
    if cells_per_line < 1:
        cells_per_line = 20
    lines, line = [], []
    for c in cells:
        line.append(c)
        if len(line) >= cells_per_line:
            lines.append(line)
            line = []
    if line:
        lines.append(line)
    return lines
