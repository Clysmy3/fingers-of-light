# -*- coding: utf-8 -*-
"""转换核心：分词 → 逐字拼音 → 点位映射 → 省调/简写 → 方序输出。

分层约定（与 braille_table.py 的"字符串=一方、列表=多方"契约对接）：
  convert(text) 返回
    cells   扁平方列表（点号串），用于方数统计与结果串
    detail  逐字明细 [(字符, 拼音, [点号串]), ...]
    groups  分词连写单位列表（' / ' 连接展示）
    unknown 无法转换的字符 [(全局序号, 字符), ...]
"""

try:
    import jieba
except ImportError:          # 未安装 jieba 时退化为单字切分
    jieba = None

from pypinyin import lazy_pinyin, Style

from braille_table import (
    SHENGMU, YUNMU, TONE, PUNCT, DIGITS, DIGIT_PREFIX,
    SELF_SYLLABLES, Y_FINALS, W_FINALS, FINAL_FIX,
    SPECIAL_TA, SPECIAL_TA_PREFIX, SHORTHAND,
    KEEP_TONE_SYLLABLES, KEEP_TONE_CHARS,
)

# 10.2.5：这五个零声音节省写的是"非常规"调（其余调不省）
_Y_SPECIAL_OMIT = {'yi': '1', 'er': '2', 'wo': '3', 'ye': '3', 'you': '3'}
# 10.2.2：这些声母的音节省写阳平调（tóu 不省）
_YANG_INITIALS = ('p', 'm', 't', 'n', 'h', 'q', 'ch', 'r', 'c')
_INITIAL_ORDER = ('zh', 'ch', 'sh', 'b', 'p', 'm', 'f', 'd', 't', 'n', 'l',
                  'g', 'k', 'h', 'j', 'q', 'x', 'r', 'z', 'c', 's')

# 半角标点按同符号处理（输入容错，非方案新增符号）
_ASCII_PUNCT = {
    '.': '。', ',': '，', '?': '？', '!': '！', ';': '；', ':': '：',
    '(': '（', ')': '）',
}


def _segment(text):
    """第 12 章 分词连写：优先以词为单位；4 字以上长词按语节切分。

    jieba 的词界 ≠ 方案的连写单位，这里做两组近似合并：
      ① 单字人称代词（他/她/它/你/我）与相邻词并为一个连写单位（如"他用"）
      ② 以"的/么"结尾的词与后一短词合并（如"怎么/样"→"怎么样"）
    """
    if jieba is not None:
        words = [w for w in jieba.lcut(text) if w.strip()]
    else:
        words = list(text)

    merged = []
    i = 0
    pronouns = {'他', '她', '它', '你', '我'}
    while i < len(words):
        w = words[i]
        nxt = words[i + 1] if i + 1 < len(words) else ''
        if (w in pronouns or w.endswith(('的', '么'))) and nxt \
                and all('\u4e00' <= c <= '\u9fff' for c in nxt) \
                and len(nxt) <= 3 and w[-1] != nxt[-1]:
            merged.append(w + nxt)
            i += 2
        else:
            merged.append(w)
            i += 1
    # ③ 后附成分（们/了）单独成词时向左并入（如"孩子+们"→"孩子们"）
    attached = []
    for w in merged:
        if w in ('们', '了') and attached \
                and all('\u4e00' <= c <= '\u9fff' for c in attached[-1]):
            attached[-1] += w
        else:
            attached.append(w)
    words = attached

    # 12.2.3：多音节长词适当切分（每段 ≤3 字，尽量避免单字节）
    result = []
    for w in words:
        if len(w) <= 3 or not all('\u4e00' <= c <= '\u9fff' for c in w):
            result.append(w)
            continue
        n, sizes = len(w), []
        r = n % 3
        if n == 4 and w[0] in '的了':
            sizes = [1, 3]                       # 前附成分"的/了"单独成节
        elif r == 0:
            sizes = [3] * (n // 3)
        elif r == 2:
            sizes = [2] + [3] * ((n - 2) // 3)
        else:                                    # r == 1
            sizes = [2, 2] + [3] * ((n - 4) // 3)
        pos = 0
        for s in sizes:
            result.append(w[pos:pos + s])
            pos += s
    return result


def _is_han(ch):
    return '\u4e00' <= ch <= '\u9fff'


def _split_pinyin(base):
    """拼音 → (声母, 规范韵母)。处理 y/w 隔音字母与 j/q/x+ü。"""
    if base in Y_FINALS:
        return '', Y_FINALS[base]
    if base in W_FINALS:
        return '', W_FINALS[base]
    for ini in _INITIAL_ORDER:
        if base.startswith(ini):
            rest = base[len(ini):]
            if ini in ('j', 'q', 'x') and rest.startswith('u'):
                rest = 'v' + rest[1:]            # ju/que/juan → v/ve/van
            return ini, FINAL_FIX.get(rest, rest)
    return '', FINAL_FIX.get(base, base)


def _is_zero_initial(base):
    """是否零声母音节（y/w 为隔音字母，不算声母）。"""
    ini, _ = _split_pinyin(base)
    return ini == ''


def _tone_omitted(base, tone, initial, char, next_is_zero):
    """第 10.2 条 声调省写规则，逐条对应方案原文。"""
    if tone == '5':                              # 轻声不设符号
        return True
    if (base, tone) in KEEP_TONE_SYLLABLES:      # 10.2.8 问
        return False
    if char in KEEP_TONE_CHARS and tone == '4':  # 10.2.8 再
        return False
    if base in SELF_SYLLABLES and next_is_zero:  # 10.2.7 慈爱/事业
        return False
    if base in _Y_SPECIAL_OMIT:                  # 10.2.5 一而我也友
        return tone == _Y_SPECIAL_OMIT[base]
    if base == 'o':                              # 10.2.6 o 系省写
        return True
    if base == 'e':                              # 10.2.6 ê 系不省写
        return False
    if not initial:                              # 10.2.4 零声母省去声
        return tone == '4'
    if initial == 'f':                           # 10.2.1 f 省阴平
        return True
    if initial in _YANG_INITIALS:                # 10.2.2 省阳平（tóu 不省）
        return tone == '2' and base != 'tou'
    return tone == '4' and base not in ('le', 'zi')   # 10.2.3（lè、zì 不省）


def _pinyin_of(ch):
    if not _is_han(ch):
        return ''
    py = lazy_pinyin(ch, style=Style.TONE3, neutral_tone_with_five=True)[0]
    return py if py[-1:] in '12345' else py + '5'   # 无调兜底按轻声


def _convert_word(word, start_pos, prev_digit):
    """转换一个连写单位。

    返回 (cells, detail, unknown, prev_digit)。
    prev_digit 表示上一个输出字符是否数字（数字号跨词共用，附录 B）。
    next_zero 只在本连写单位内判断（10.2.7 / 11.2 均限"连写"）。
    """
    cells, detail, unknown = [], [], []
    chars = list(word)
    n = len(chars)
    for i, ch in enumerate(chars):
        if ch.isdigit():
            seq = [DIGIT_PREFIX, DIGITS[ch]] if not prev_digit \
                else [DIGITS[ch]]
            cells.extend(seq)
            detail.append((ch, '', seq))
            prev_digit = True
            continue
        prev_digit = False
        if ch in _ASCII_PUNCT:
            ch = _ASCII_PUNCT[ch]
        if ch in PUNCT:
            v = PUNCT[ch]
            d = [v] if isinstance(v, str) else list(v)
            cells.extend(d)
            detail.append((ch, '', d))
            continue
        py = _pinyin_of(ch)
        if not py:
            unknown.append((start_pos + i + 1, ch))
            detail.append((ch, '', []))
            continue
        base, tone = py[:-1], py[-1]
        next_zero = (i + 1 < n and _is_han(chars[i + 1])
                     and _is_zero_initial(_pinyin_of(chars[i + 1])[:-1]))

        # 11.1 简写：仅限列出的读音；11.2 后接零声母音节时不简写
        key = (ch, py)
        if key in SHORTHAND and not next_zero:
            seq = SHORTHAND[key]
            seq = [seq] if isinstance(seq, str) else list(seq)
        elif ch == '他' and base == 'ta' and tone == '1':
            seq = list(SPECIAL_TA)               # 9.4 他 = t+a，不标调
        elif ch == '它' and base == 'ta' and tone == '1':
            seq = [SPECIAL_TA_PREFIX] + list(SPECIAL_TA)   # 9.4 它
        elif base in SELF_SYLLABLES:             # 9.2 声母自成音节
            seq = [SHENGMU[base[:-1]]]
            if not _tone_omitted(base, tone, base[:-1], ch, next_zero):
                seq.append(TONE[tone])
        else:
            ini, final = _split_pinyin(base)
            seq = ([SHENGMU[ini]] if ini else []) + [YUNMU[final]]
            if not _tone_omitted(base, tone, ini, ch, next_zero):
                seq.append(TONE[tone])
        cells.extend(seq)
        detail.append((ch, py, seq))
    return cells, detail, unknown, prev_digit


def convert(text):
    """主函数：中文文本 → 盲文方序与逐字明细。"""
    words = _segment(text)
    cells, detail, unknown = [], [], []
    prev_digit = False
    pos = 0
    for w in words:
        wc, wd, wu, prev_digit = _convert_word(w, pos, prev_digit)
        cells.extend(wc)
        detail.extend(wd)
        unknown.extend(wu)
        pos += len(w)
    return {'cells': cells, 'detail': detail,
            'groups': words, 'unknown': unknown}


def to_braille_text(cells):
    """点号串列表 → 可直接显示/导出的 Unicode 盲文串。"""
    from braille_table import dots_to_unicode
    out = []
    for c in cells:
        try:
            out.append(dots_to_unicode(c))
        except ValueError:
            out.append('⿿')
    return ''.join(out)
