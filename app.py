# -*- coding: utf-8 -*-
"""指尖之光 · 汉语盲文转换工具 —— Flask 入口与视图组装。

视图语义（命名即文档）：
  cells  扁平方列表 —— 用于"N 方"计数与结果串
  lines  分行二维列表 —— 用于打印排版
  detail 逐字四项明细 —— 用于拼音-盲文对照表
"""
import os
import sqlite3

from flask import (Flask, flash, redirect, render_template,
                   request, url_for)

from braille_table import dots_to_unicode, cell_grid
from converter import convert, to_braille_text
from layout import wrap

app = Flask(__name__)
app.secret_key = 'fingers-of-light-dev'
app.jinja_env.globals['cell_grid'] = cell_grid   # 模板画六点图用

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, 'data', 'history.db')


def _db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    conn = sqlite3.connect(DB)
    conn.execute("""CREATE TABLE IF NOT EXISTS history(
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        text TEXT NOT NULL,
                        braille TEXT NOT NULL,
                        created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return conn


def _load_history(limit=20):
    conn = _db()
    rows = conn.execute('SELECT id, text, created FROM history '
                        'ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
    conn.close()
    return rows


@app.route('/', methods=['GET', 'POST'])
def index():
    text = ''
    per_line = 20
    view = None
    if request.method == 'POST':
        text = request.form.get('text', '').strip()
        try:
            per_line = int(request.form.get('per_line', 20) or 20)
        except ValueError:
            per_line = 20
        if not text:
            flash('请输入要转换的文本', 'danger')
        else:
            try:
                result = convert(text)
                braille = to_braille_text(result['cells'])
                conn = _db()
                conn.execute('INSERT INTO history(text, braille) VALUES(?,?)',
                             (text, braille))
                conn.commit()
                conn.close()
                view = _build_view(result, per_line)
            except ValueError as e:      # 规则表脏数据：入口拦截，不白屏
                flash(f'转换失败：{e}（请检查 braille_table.py 的点号串）',
                      'danger')
    return render_template('index.html', view=view, text=text,
                           per_line=per_line, history=_load_history())


def _build_view(result, per_line):
    cells = result['cells']
    lines = wrap(cells, per_line)
    return {
        'cells': cells,
        'lines': lines,
        'groups': result['groups'],
        'unknown': result['unknown'],
        'text': to_braille_text(cells),
        'detail': [(ch, py,
                    [dots_to_unicode(d) for d in seq if d != ''],
                    [cell_grid(d) for d in seq if d != ''])
                   for ch, py, seq in result['detail']],
        'print_lines': [[dots_to_unicode(c) for c in ln] for ln in lines],
    }


@app.route('/history/<int:hid>/delete', methods=['POST'])
def delete(hid):
    conn = _db()
    conn.execute('DELETE FROM history WHERE id=?', (hid,))
    conn.commit()
    conn.close()
    flash('已删除该条记录', 'success')
    return redirect(url_for('index'))


@app.route('/history/delete_batch', methods=['POST'])
def delete_batch():
    ids = [int(x) for x in request.form.getlist('pick') if x.isdigit()]
    if ids:
        conn = _db()
        conn.executemany('DELETE FROM history WHERE id=?',
                         [(i,) for i in ids])
        conn.commit()
        conn.close()
        flash(f'已删除 {len(ids)} 条选中记录', 'success')
    return redirect(url_for('index'))


@app.route('/history/clear', methods=['POST'])
def clear_history():
    conn = _db()
    conn.execute('DELETE FROM history')
    conn.commit()
    conn.close()
    flash('历史记录已清空', 'success')
    return redirect(url_for('index'))


@app.route('/history/<int:hid>/reload', methods=['POST'])
def reload_history(hid):
    conn = _db()
    row = conn.execute('SELECT text FROM history WHERE id=?', (hid,)).fetchone()
    conn.close()
    if row:
        flash('已载入历史文本，修改后重新转换', 'success')
        return render_template('index.html', view=None, text=row[0],
                               per_line=20, history=_load_history())
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)
