from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), "vocabulary.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS vocabulary (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                japanese TEXT NOT NULL,
                reading TEXT,
                meaning TEXT NOT NULL,
                meaning_en TEXT,
                example TEXT,
                level TEXT DEFAULT 'N5',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS grammar (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pattern TEXT NOT NULL,
                meaning TEXT NOT NULL,
                explanation TEXT,
                example TEXT,
                level TEXT DEFAULT 'N5',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        g_count = conn.execute("SELECT COUNT(*) FROM grammar").fetchone()[0]
        if g_count == 0:
            g_samples = [
                ("～たい", "muốn làm ~",
                 "Gắn vào thân động từ (bỏ ます). Diễn tả mong muốn của người nói.",
                 "日本に行きたいです。(Tôi muốn đi Nhật.)", "N5"),
                ("～てください", "xin hãy ~",
                 "Động từ thể て + ください. Dùng để nhờ vả hoặc yêu cầu lịch sự.",
                 "ここに名前を書いてください。(Hãy viết tên vào đây.)", "N5"),
                ("～ている", "đang ~ / trạng thái ~",
                 "Động từ thể て + いる. Diễn tả hành động đang diễn ra hoặc trạng thái kéo dài.",
                 "今、ご飯を食べている。(Bây giờ tôi đang ăn cơm.)", "N5"),
                ("～ことができる", "có thể ~",
                 "Động từ thể từ điển + ことができる. Diễn tả khả năng.",
                 "日本語を話すことができます。(Tôi có thể nói tiếng Nhật.)", "N4"),
            ]
            conn.executemany(
                "INSERT INTO grammar (pattern, meaning, explanation, example, level) VALUES (?,?,?,?,?)",
                g_samples
            )
        # Migrate: add meaning_en column if not exists
        cols = [r[1] for r in conn.execute("PRAGMA table_info(vocabulary)").fetchall()]
        if "meaning_en" not in cols:
            conn.execute("ALTER TABLE vocabulary ADD COLUMN meaning_en TEXT")
        # Seed some sample words
        count = conn.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
        if count == 0:
            samples = [
                ("桜", "さくら", "hoa anh đào", "cherry blossom", "桜が咲いている。(Hoa anh đào đang nở.)", "N5"),
                ("猫", "ねこ", "con mèo", "cat", "猫が好きです。(Tôi thích mèo.)", "N5"),
                ("食べる", "たべる", "ăn", "to eat", "ご飯を食べる。(Ăn cơm.)", "N5"),
                ("綺麗", "きれい", "đẹp, sạch", "beautiful, clean", "綺麗な花。(Bông hoa đẹp.)", "N4"),
                ("旅行", "りょこう", "du lịch", "travel", "旅行が大好き。(Tôi rất thích du lịch.)", "N4"),
            ]
            conn.executemany(
                "INSERT INTO vocabulary (japanese, reading, meaning, meaning_en, example, level) VALUES (?,?,?,?,?,?)",
                samples
            )
        conn.commit()


@app.route("/")
def home():
    db = get_db()
    total = db.execute("SELECT COUNT(*) FROM vocabulary").fetchone()[0]
    return render_template("home.html", total=total)


@app.route("/flashcard")
def index():
    db = get_db()
    words = db.execute("SELECT * FROM vocabulary ORDER BY created_at DESC").fetchall()
    return render_template("index.html", words=[dict(w) for w in words])


@app.route("/add", methods=["POST"])
def add_word():
    japanese = request.form.get("japanese", "").strip()
    reading = request.form.get("reading", "").strip()
    meaning = request.form.get("meaning", "").strip()
    meaning_en = request.form.get("meaning_en", "").strip()
    example = request.form.get("example", "").strip()
    level = request.form.get("level", "N5")

    if japanese and meaning:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO vocabulary (japanese, reading, meaning, meaning_en, example, level) VALUES (?,?,?,?,?,?)",
                (japanese, reading, meaning, meaning_en, example, level)
            )
            conn.commit()
    return redirect(url_for("index"))


@app.route("/delete/<int:word_id>", methods=["POST"])
def delete_word(word_id):
    with get_db() as conn:
        conn.execute("DELETE FROM vocabulary WHERE id=?", (word_id,))
        conn.commit()
    return redirect(url_for("index"))


@app.route("/quiz")
def quiz():
    db = get_db()
    words = db.execute("SELECT * FROM vocabulary").fetchall()
    return render_template("quiz.html", words=[dict(w) for w in words])


@app.route("/grammar")
def grammar():
    db = get_db()
    items = db.execute("SELECT * FROM grammar ORDER BY created_at DESC, id DESC").fetchall()
    return render_template("grammar.html", items=[dict(g) for g in items])


@app.route("/grammar/add", methods=["POST"])
def add_grammar():
    pattern = request.form.get("pattern", "").strip()
    meaning = request.form.get("meaning", "").strip()
    explanation = request.form.get("explanation", "").strip()
    example = request.form.get("example", "").strip()
    level = request.form.get("level", "N5")

    if pattern and meaning:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO grammar (pattern, meaning, explanation, example, level) VALUES (?,?,?,?,?)",
                (pattern, meaning, explanation, example, level)
            )
            conn.commit()
    return redirect(url_for("grammar"))


@app.route("/grammar/delete/<int:grammar_id>", methods=["POST"])
def delete_grammar(grammar_id):
    with get_db() as conn:
        conn.execute("DELETE FROM grammar WHERE id=?", (grammar_id,))
        conn.commit()
    return redirect(url_for("grammar"))


@app.route("/api/words")
def api_words():
    db = get_db()
    words = db.execute("SELECT * FROM vocabulary ORDER BY RANDOM()").fetchall()
    return jsonify([dict(w) for w in words])


if __name__ == "__main__":
    init_db()
    app.run(debug=True, port=5000)
