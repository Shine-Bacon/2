#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
503 小隊班級管理系統 — Flask 後端
執行方式: python app.py
然後開啟瀏覽器 http://localhost:5503
"""

from flask import Flask, jsonify, request, send_from_directory
import sqlite3, os, json
from datetime import datetime

app = Flask(__name__, static_folder='static')
DB_PATH = os.path.join(os.path.dirname(__file__), '503squad.db')

# ══════════════════════════════════
#  DB 連線 & 初始化
# ══════════════════════════════════
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript('''
    CREATE TABLE IF NOT EXISTS members (
        num        INTEGER PRIMARY KEY,
        name       TEXT NOT NULL,
        gender     TEXT NOT NULL DEFAULT 'F',
        support    INTEGER NOT NULL DEFAULT 0,
        in_class   INTEGER NOT NULL DEFAULT 1,
        emoji      TEXT
    );
    CREATE TABLE IF NOT EXISTS scores (
        member_num INTEGER PRIMARY KEY REFERENCES members(num),
        score      INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS score_log (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        member_num INTEGER NOT NULL REFERENCES members(num),
        delta      INTEGER NOT NULL,
        reason     TEXT,
        logged_at  TEXT DEFAULT (datetime('now','localtime'))
    );
    CREATE TABLE IF NOT EXISTS homeworks (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        subject     TEXT NOT NULL,
        title       TEXT NOT NULL,
        description TEXT,
        due_date    TEXT,
        is_done     INTEGER NOT NULL DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('now','localtime')),
        done_at     TEXT
    );
    CREATE TABLE IF NOT EXISTS officers (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        role           TEXT NOT NULL,
        role_en        TEXT NOT NULL,
        emoji          TEXT,
        is_rotating    INTEGER DEFAULT 0,
        note           TEXT
    );
    CREATE TABLE IF NOT EXISTS draw_history (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        member_num INTEGER NOT NULL REFERENCES members(num),
        session_id TEXT,
        drawn_at   TEXT DEFAULT (datetime('now','localtime'))
    );
    ''')

    # 插入同學（若還沒有）
    if c.execute('SELECT COUNT(*) FROM members').fetchone()[0] == 0:
        members = [
            (1,'謝宇倫','M',0,1,'🚀'),(2,'楊右宏','M',0,1,'⚡'),(3,'顏璿祐','M',0,1,'🔥'),
            (4,'謝家睿','M',0,1,'💪'),(5,'謝秉克','M',0,1,'🎯'),(6,'莊駿宏','M',0,1,'🌊'),
            (7,'楊秉諺','M',0,1,'🏆'),(8,'陳品勝','M',0,1,'⭐'),(9,'盧銘杉','M',0,1,'💫'),
            (10,'王芃傑','M',0,1,'🌟'),(11,'潘宇璿','M',0,1,'🛡️'),(12,'吳宥廷','M',0,1,'🎮'),
            (13,'湖芮瑄','F',1,1,'🌸'),(14,'陳柔伊','F',1,1,'💎'),
            (15,'柯芝晴','F',0,1,'✨'),(16,'簡苡安','F',0,1,'🌺'),
            (17,'張昕渝','F',0,1,'🦋'),(18,'張力云','F',1,0,'🌙'),
            (19,'莊芮搸','F',0,1,'🎀'),(20,'劉芝妘','F',0,1,'🌈'),
            (21,'朱芯宇','F',1,1,'🍀'),(22,'蔡雨芯','F',0,1,'🌻'),
            (23,'賴奕靜','F',0,1,'💐'),(24,'江晴晴','F',0,1,'🌟'),
        ]
        c.executemany('INSERT INTO members (num,name,gender,support,in_class,emoji) VALUES (?,?,?,?,?,?)', members)
        c.executemany('INSERT INTO scores (member_num,score) VALUES (?,0)', [(m[0],) for m in members])

    if c.execute('SELECT COUNT(*) FROM officers').fetchone()[0] == 0:
        officers = [
            ('班長','Class Rep','👑',1,'輪流制'),
            ('體育長','Sports Chief','⚽',0,''),
            ('美勞長','Art Chief','🎨',0,''),
            ('自然長','Science Chief','🔬',0,''),
            ('閩南語長','Taiwanese Chief','🗣️',0,''),
            ('社會長','Social Studies','🌍',0,''),
        ]
        c.executemany('INSERT INTO officers (role,role_en,emoji,is_rotating,note) VALUES (?,?,?,?,?)', officers)

    conn.commit()
    conn.close()
    print(f"✅ DB 已就緒: {DB_PATH}")

# ══════════════════════════════════
#  API — MEMBERS
# ══════════════════════════════════
@app.route('/api/members')
def api_members():
    conn = get_db()
    rows = conn.execute('''
        SELECT m.*, s.score, s.updated_at as score_updated
        FROM members m LEFT JOIN scores s ON m.num=s.member_num
        ORDER BY m.num
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/officers')
def api_officers():
    conn = get_db()
    rows = conn.execute('SELECT * FROM officers ORDER BY id').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ══════════════════════════════════
#  API — SCORES
# ══════════════════════════════════
@app.route('/api/scores', methods=['GET'])
def api_scores_get():
    conn = get_db()
    rows = conn.execute('''
        SELECT m.num, m.name, m.emoji, s.score
        FROM members m JOIN scores s ON m.num=s.member_num
        ORDER BY s.score DESC, m.num
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/scores/change', methods=['POST'])
def api_scores_change():
    data = request.json
    nums  = data.get('nums', [])
    delta = int(data.get('delta', 0))
    reason = data.get('reason', '')
    if not nums or delta == 0:
        return jsonify({'error': 'invalid'}), 400

    conn = get_db()
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    updated = []
    for n in nums:
        conn.execute('''
            UPDATE scores SET score=MAX(0,score+?), updated_at=?
            WHERE member_num=?
        ''', (delta, now, n))
        conn.execute('''
            INSERT INTO score_log (member_num,delta,reason,logged_at)
            VALUES (?,?,?,?)
        ''', (n, delta, reason, now))
        row = conn.execute('SELECT score FROM scores WHERE member_num=?', (n,)).fetchone()
        updated.append({'num': n, 'score': row['score']})
    conn.commit()
    conn.close()
    return jsonify({'ok': True, 'updated': updated})

@app.route('/api/scores/reset', methods=['POST'])
def api_scores_reset():
    conn = get_db()
    conn.execute('UPDATE scores SET score=0, updated_at=datetime("now","localtime")')
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/score_log')
def api_score_log():
    limit = request.args.get('limit', 30)
    conn = get_db()
    rows = conn.execute('''
        SELECT l.id, m.num, m.name, l.delta, l.reason, l.logged_at
        FROM score_log l JOIN members m ON l.member_num=m.num
        ORDER BY l.id DESC LIMIT ?
    ''', (limit,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

# ══════════════════════════════════
#  API — HOMEWORKS
# ══════════════════════════════════
@app.route('/api/homeworks', methods=['GET'])
def api_hw_get():
    f = request.args.get('filter', 'all')
    conn = get_db()
    q = 'SELECT * FROM homeworks'
    if f == 'todo':   q += ' WHERE is_done=0'
    elif f == 'done': q += ' WHERE is_done=1'
    elif f not in ('all','todo','done'): q += f" WHERE subject='{f}'"
    q += ' ORDER BY is_done ASC, due_date ASC, id DESC'
    rows = conn.execute(q).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/homeworks', methods=['POST'])
def api_hw_add():
    d = request.json
    if not d.get('title'):
        return jsonify({'error': 'title required'}), 400
    conn = get_db()
    cur = conn.execute('''
        INSERT INTO homeworks (subject,title,description,due_date)
        VALUES (?,?,?,?)
    ''', (d.get('subject','其他'), d['title'], d.get('description',''), d.get('due_date','')))
    row = conn.execute('SELECT * FROM homeworks WHERE id=?', (cur.lastrowid,)).fetchone()
    conn.commit()
    conn.close()
    return jsonify(dict(row))

@app.route('/api/homeworks/<int:hid>', methods=['PATCH'])
def api_hw_patch(hid):
    d = request.json
    conn = get_db()
    hw = conn.execute('SELECT * FROM homeworks WHERE id=?', (hid,)).fetchone()
    if not hw:
        return jsonify({'error': 'not found'}), 404
    if 'is_done' in d:
        done_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S') if d['is_done'] else None
        conn.execute('UPDATE homeworks SET is_done=?, done_at=? WHERE id=?', (int(d['is_done']), done_at, hid))
    conn.commit()
    row = conn.execute('SELECT * FROM homeworks WHERE id=?', (hid,)).fetchone()
    conn.close()
    return jsonify(dict(row))

@app.route('/api/homeworks/<int:hid>', methods=['DELETE'])
def api_hw_delete(hid):
    conn = get_db()
    conn.execute('DELETE FROM homeworks WHERE id=?', (hid,))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# ══════════════════════════════════
#  API — DRAW
# ══════════════════════════════════
@app.route('/api/draw/history', methods=['GET'])
def api_draw_get():
    conn = get_db()
    rows = conn.execute('''
        SELECT d.id, m.num, m.name, m.emoji, d.drawn_at
        FROM draw_history d JOIN members m ON d.member_num=m.num
        ORDER BY d.id DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/draw/record', methods=['POST'])
def api_draw_record():
    d = request.json
    num = d.get('num')
    if not num:
        return jsonify({'error': 'num required'}), 400
    conn = get_db()
    conn.execute('INSERT INTO draw_history (member_num, session_id) VALUES (?,?)',
                 (num, d.get('session_id', '')))
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

@app.route('/api/draw/reset', methods=['POST'])
def api_draw_reset():
    conn = get_db()
    conn.execute('DELETE FROM draw_history')
    conn.commit()
    conn.close()
    return jsonify({'ok': True})

# ══════════════════════════════════
#  API — DB STATS
# ══════════════════════════════════
@app.route('/api/db/stats')
def api_db_stats():
    conn = get_db()
    stats = {}
    for t in ['members','scores','score_log','homeworks','officers','draw_history']:
        stats[t] = conn.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]
    stats['db_size'] = os.path.getsize(DB_PATH)
    conn.close()
    return jsonify(stats)

# ══════════════════════════════════
#  Serve Frontend
# ══════════════════════════════════
@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

@app.after_request
def add_cors(resp):
    resp.headers['Access-Control-Allow-Origin'] = '*'
    resp.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    resp.headers['Access-Control-Allow-Methods'] = 'GET,POST,PATCH,DELETE,OPTIONS'
    return resp

@app.route('/', defaults={'path': ''}, methods=['OPTIONS'])
@app.route('/<path:path>', methods=['OPTIONS'])
def options_handler(path):
    return '', 204

if __name__ == '__main__':
    init_db()
    print("🚀 503 小隊系統啟動中...")
    print("📱 請開啟瀏覽器：http://localhost:5503")
    print("🛑 按 Ctrl+C 停止")
    app.run(host='0.0.0.0', port=5503, debug=False)
