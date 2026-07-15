from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from supabase import create_client
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "schedule-app-secret-2026")

# Supabase接続
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY")

def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

# ユーザー情報
USER_CREDS = {
    "乾 貴規":     "taka123",
    "和田 章":     "userApass",
    "山田 尚子":   "userBpass",
    "熱田 衣智":   "userCpass",
    "商談室(設備)": "room123",
    "admin":       "admin999"
}

USER_COLORS = {
    "乾 貴規":     "#4FC3F7",
    "和田 章":     "#81C784",
    "山田 尚子":   "#F06292",
    "熱田 衣智":   "#FFB74D",
    "商談室(設備)": "#CE93D8",
}

HOLIDAYS = {
    "2025-01-01":"元日","2025-01-13":"成人の日","2025-02-11":"建国記念の日",
    "2025-02-23":"天皇誕生日","2025-02-24":"天皇誕生日 振替","2025-03-20":"春分の日",
    "2025-04-29":"昭和の日","2025-05-03":"憲法記念日","2025-05-04":"みどりの日",
    "2025-05-05":"こどもの日","2025-05-06":"こどもの日 振替","2025-07-21":"海の日",
    "2025-08-11":"山の日","2025-09-15":"敬老の日","2025-09-23":"秋分の日",
    "2025-10-13":"スポーツの日","2025-11-03":"文化の日","2025-11-23":"勤労感謝の日",
    "2025-11-24":"勤労感謝の日 振替",
    "2026-01-01":"元日","2026-01-12":"成人の日","2026-02-11":"建国記念の日",
    "2026-02-23":"天皇誕生日","2026-03-20":"春分の日","2026-04-29":"昭和の日",
    "2026-05-03":"憲法記念日","2026-05-04":"みどりの日","2026-05-05":"こどもの日",
    "2026-05-06":"こどもの日 振替","2026-07-20":"海の日","2026-08-11":"山の日",
    "2026-09-21":"敬老の日","2026-09-22":"国民の休日","2026-09-23":"秋分の日",
    "2026-10-12":"スポーツの日","2026-11-03":"文化の日","2026-11-23":"勤労感謝の日",
    "2027-01-01":"元日","2027-01-11":"成人の日","2027-02-11":"建国記念の日",
    "2027-02-23":"天皇誕生日","2027-03-21":"春分の日","2027-03-22":"春分の日 振替",
    "2027-04-29":"昭和の日","2027-05-03":"憲法記念日","2027-05-04":"みどりの日",
    "2027-05-05":"こどもの日","2027-07-19":"海の日","2027-08-11":"山の日",
    "2027-09-20":"敬老の日","2027-09-23":"秋分の日","2027-10-11":"スポーツの日",
    "2027-11-03":"文化の日","2027-11-23":"勤労感謝の日",
}

COLOR_PALETTE = {
    "青系 🐳":  "#e3f2fd",
    "赤系 🍎":  "#ffe3e3",
    "緑系 🍏":  "#e8f5e9",
    "黄系 🍋":  "#fffde7",
    "橙系 🍊":  "#fff3e0",
    "紫系 🍇":  "#f3e5f5",
    "桃系 🌸":  "#fce4ec",
    "茶系 🐻":  "#efebe9",
    "灰系 🐘":  "#f5f5f5",
    "水色 💧":  "#e0f7fa",
}

def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if "username" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

# ==========================================
# ログイン・ログアウト
# ==========================================
@app.route("/", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        if username in USER_CREDS and USER_CREDS[username] == password:
            session["username"] = username
            return redirect(url_for("week_view"))
        error = "パスワードが間違っています。"
    return render_template("login.html", users=list(USER_CREDS.keys()), error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

# ==========================================
# 組織週間ビュー
# ==========================================
@app.route("/week")
@login_required
def week_view():
    supabase = get_supabase()
    today = datetime.today().date()
    # 今週の日曜日を起点に
    days_since_sunday = (today.weekday() + 1) % 7
    start_of_week = today - timedelta(days=days_since_sunday)

    # 前週・次週のナビゲーション
    offset = int(request.args.get("offset", 0))
    start_of_week = start_of_week + timedelta(weeks=offset)
    week_days = [start_of_week + timedelta(days=i) for i in range(7)]

    # 予定を取得
    res = supabase.table("schedules").select("*").execute()
    schedules = res.data if res.data else []

    users = [u for u in USER_CREDS.keys() if u != "admin"]

    return render_template("week.html",
        username=session["username"],
        users=users,
        week_days=week_days,
        schedules=schedules,
        today=today,
        offset=offset,
        user_colors=USER_COLORS,
        color_palette=COLOR_PALETTE,
        holidays=HOLIDAYS,
    )

# ==========================================
# 個人月間ビュー
# ==========================================
@app.route("/month")
@login_required
def month_view():
    supabase = get_supabase()
    users = [u for u in USER_CREDS.keys() if u != "admin"]
    select_user = request.args.get("user", users[0])

    res = supabase.table("schedules").select("*").eq("user_name", select_user).execute()
    schedules = res.data if res.data else []

    # FullCalendar用イベントリストに変換
    events = []
    for s in schedules:
        bg = s.get("color") or USER_COLORS.get(s["user_name"], "#90CAF9")
        events.append({
            "id": s["id"],
            "title": f"{s['start_time']} {s['title']}",
            "start": f"{s['date']}T{s['start_time']}:00",
            "end":   f"{s['date']}T{s['end_time']}:00",
            "backgroundColor": bg,
            "borderColor": bg,
            "textColor": "#333",
        })

    return render_template("month.html",
        username=session["username"],
        users=users,
        select_user=select_user,
        events=events,
        color_palette=COLOR_PALETTE,
    )

# ==========================================
# API：予定の登録・更新・削除
# ==========================================
@app.route("/api/schedule/add", methods=["POST"])
@login_required
def add_schedule():
    supabase = get_supabase()
    data = request.json
    supabase.table("schedules").insert({
        "user_name":  data["user_name"],
        "category":   "カスタム",
        "title":      data["title"],
        "date":       data["date"],
        "start_time": data["start_time"],
        "end_time":   data["end_time"],
        "created_by": session["username"],
        "color":      data.get("color", ""),
    }).execute()
    return jsonify({"status": "ok"})

@app.route("/api/schedule/<int:event_id>", methods=["GET"])
@login_required
def get_schedule(event_id):
    supabase = get_supabase()
    res = supabase.table("schedules").select("*").eq("id", event_id).execute()
    if res.data:
        return jsonify(res.data[0])
    return jsonify({}), 404

@app.route("/api/schedule/update", methods=["POST"])
@login_required
def update_schedule():
    supabase = get_supabase()
    data = request.json
    event_id = data["id"]
    # 権限チェック
    res = supabase.table("schedules").select("created_by").eq("id", event_id).execute()
    if res.data:
        creator = res.data[0]["created_by"]
        if creator != session["username"] and session["username"] != "admin":
            return jsonify({"status": "error", "message": "権限がありません"}), 403
    supabase.table("schedules").update({
        "user_name":  data["user_name"],
        "title":      data["title"],
        "date":       data["date"],
        "start_time": data["start_time"],
        "end_time":   data["end_time"],
        "color":      data.get("color", ""),
    }).eq("id", event_id).execute()
    return jsonify({"status": "ok"})

@app.route("/api/schedule/delete/<int:event_id>", methods=["POST"])
@login_required
def delete_schedule(event_id):
    supabase = get_supabase()
    res = supabase.table("schedules").select("created_by").eq("id", event_id).execute()
    if res.data:
        creator = res.data[0]["created_by"]
        if creator != session["username"] and session["username"] != "admin":
            return jsonify({"status": "error", "message": "権限がありません"}), 403
    supabase.table("schedules").delete().eq("id", event_id).execute()
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(debug=True)
