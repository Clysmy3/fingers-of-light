# -*- coding: utf-8 -*-
"""自检脚本：改完规则表后必跑。

三条防线：
  ① 表项合法性：所有点位串只含 1~6 且不重复（fail-fast，防脏数据入库）
  ② 方数不变量：总方数 = 逐字方数累加（防丢方/多方）
  ③ 规则用例：与《国家通用盲文方案》原文例词逐条比对
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from braille_table import (SHENGMU, YUNMU, TONE, PUNCT, DIGITS,
                           DIGIT_PREFIX, dots_to_unicode)
from converter import convert, to_braille_text

FAILED = []


def check(name, cond, extra=''):
    mark = '✅' if cond else '❌'
    print(f'{mark} {name}' + (f'  {extra}' if extra and not cond else ''))
    if not cond:
        FAILED.append(name)


def valid_cell(s):
    return isinstance(s, str) and s and all(c in '123456' for c in s) \
        and len(set(s)) == len(s)


# ---------- ① 表项合法性 ----------
bad = [k for k, v in {**SHENGMU, **YUNMU, DIGIT_PREFIX: DIGIT_PREFIX}.items()
       if not valid_cell(v)]
bad += [k for k, v in TONE.items() if k != '5' and not valid_cell(v)]  # '5'=轻声无符号
bad += [k for k, v in DIGITS.items() if not valid_cell(v)]
bad += [f'PUNCT:{k}' for k, v in PUNCT.items()
        if not (valid_cell(v) if isinstance(v, str)
                else all(valid_cell(x) for x in v))]
check('① 规则表无非法点号串', not bad, str(bad))

# ---------- ② 方数不变量 ----------
for text in ('今天天气很好', '今天天气很好，出太阳了',
             '中华人民共和国的孩子们很快乐，每年都去图书馆。'):
    r = convert(text)
    total, s = len(r['cells']), sum(len(d[2]) for d in r['detail'])
    check(f'② 不变量：{text[:10]}…', total == s, f'{total} != {s}')

# ---------- ③ 规则用例（对照方案原文） ----------
R = convert


def cells(text):
    return R(text)['cells']


def u(text):
    return to_braille_text(R(text)['cells'])


# 9.2 声母自成音节 + 10.2.3 zì 不省
check('③ 自(zi4)=声母单方+去声', u('自') == to_braille_text(['1356', '23']), u('自'))
# 10.2.2 h 省阳平：华(hua2) 无调号；国(guo2) 阳平必标（点 2）
check('③ 华=⠓⠿', u('华') == '⠓⠿', u('华'))
check('③ 国=⠛⠕⠂', u('国') == '⠛⠕⠂', u('国'))
# 10.2.3 g 省去声：共(gong4) 无调号
check('③ 共=⠛⠲', u('共') == '⠛⠲', u('共'))
# 11.1 简写
check('③ 你的=⠝⠙', u('你的') == '⠝⠙', u('你的'))
# 11.2 + 9.4：他用——"他"不简写，用 t+a 不标调；用=iong
check('③ 他用=⠞⠔⠹', u('他用') == '⠞⠔⠹', u('他用'))
# 10.2.8 问不省去声；再不省去声
check('③ 问=…⠆', u('问').endswith('⠆'), u('问'))
check('③ 再=…⠆', u('再').endswith('⠆'), u('再'))
# 10.2.5 我(wo3) 省调 → 单方
check('③ 我=⠕', u('我') == '⠕', u('我'))
# 10.2.1 f 省阴平：分(fen1) 无调号
check('③ 分=⠋⠴', u('分') == '⠋⠴', u('分'))
# 10.2.4 零声母省去声：爱(ai4)=⠪
check('③ 爱=⠪', u('爱') == '⠪', u('爱'))
# 12.2.3 长词按语节切分
g = R('中华人民共和国')['groups']
check('③ 长词切分 中华/人民/共和国', g == ['中华', '人民', '共和国'], str(g))
# 9.2 例：知识(zhi1 shi2)——识 shi2 属 10.2.3 组但非去声，调号保留
check('③ 知识=⠌⠁⠱⠂', u('知识') == '⠌⠁⠱⠂', u('知识'))
# 方案 9.1 例：中(zhong1)=⠌⠲⠁
check('③ 中=⠌⠲⠁', u('中') == '⠌⠲⠁', u('中'))
# 数字：连续数字共用一个数字号（附录 B）
check('③ 2024年 数字号共用', cells('2024').count('3456') == 1, u('2024'))
# 多方标点（第 8 章）
check('③ 句号两方', cells('。') == ['5', '23'], str(cells('。')))
# 10.2.7 慈爱：cí 不省阳平——c 是声母自成音节单方 + 调号，共 2 方
r = R('慈爱')
ci_cells = [seq for ch, py, seq in r['detail'] if ch == '慈'][0]
check('③ 慈(cí)连写零声母时保调', len(ci_cells) == 2, str(ci_cells))
# 容错：不可转换字符进入 unknown，不抛异常
r = R('今天★天气')
check('③ 不可转换字符进 unknown', (3, '★') in r['unknown'], str(r['unknown']))

print()
if FAILED:
    print(f'自检未通过：{len(FAILED)} 项 —— {FAILED}')
    sys.exit(1)
print('自检通过：表项合法、不变量成立、方案用例全部一致。')
