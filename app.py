import csv
import io
import os
from flask import Flask, Response, redirect, render_template_string, request, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

app = Flask(__name__)

db_url = os.environ.get("DATABASE_URL", "sqlite:///kompyuterlar_local.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql+psycopg2://", 1)
elif db_url.startswith("postgresql://"):
    db_url = db_url.replace("postgresql://", "postgresql+psycopg2://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class IshlabChiqaruvchi(db.Model):
    __tablename__ = "ishlab_chiqaruvchilar"
    ID = db.Column(db.Integer, primary_key=True)
    Nomi = db.Column(db.String(120), nullable=False, unique=True)
    kompyuterlar = db.relationship("Kompyuter", backref="ishlab_chiqaruvchi", lazy=True)


class Kompyuter(db.Model):
    __tablename__ = "kompyuterlar"
    KompyuterID = db.Column(db.Integer, primary_key=True)
    Nomi = db.Column(db.String(150), nullable=False)
    Protsessor = db.Column(db.String(120), nullable=False)
    RAM = db.Column(db.String(60), nullable=False)
    Narx = db.Column(db.Float, nullable=False)
    IshlabChiqaruvchiID = db.Column(
        db.Integer, db.ForeignKey("ishlab_chiqaruvchilar.ID"), nullable=False
    )


def boshlangich_malumot():
    if IshlabChiqaruvchi.query.count() == 0:
        brands = [
            IshlabChiqaruvchi(Nomi="Asus"),
            IshlabChiqaruvchi(Nomi="Lenovo"),
            IshlabChiqaruvchi(Nomi="HP"),
            IshlabChiqaruvchi(Nomi="Apple"),
        ]
        db.session.add_all(brands)
        db.session.commit()

    if Kompyuter.query.count() == 0:
        asus = IshlabChiqaruvchi.query.filter_by(Nomi="Asus").first()
        lenovo = IshlabChiqaruvchi.query.filter_by(Nomi="Lenovo").first()
        hp = IshlabChiqaruvchi.query.filter_by(Nomi="HP").first()
        apple = IshlabChiqaruvchi.query.filter_by(Nomi="Apple").first()

        items = [
            Kompyuter(
                Nomi="Asus VivoBook 15",
                Protsessor="Intel Core i5-1335U",
                RAM="16 GB",
                Narx=680.0,
                IshlabChiqaruvchiID=asus.ID,
            ),
            Kompyuter(
                Nomi="Lenovo ThinkPad E14",
                Protsessor="AMD Ryzen 5 7530U",
                RAM="16 GB",
                Narx=740.0,
                IshlabChiqaruvchiID=lenovo.ID,
            ),
            Kompyuter(
                Nomi="HP Pavilion Aero 13",
                Protsessor="AMD Ryzen 7 7735U",
                RAM="16 GB",
                Narx=820.0,
                IshlabChiqaruvchiID=hp.ID,
            ),
            Kompyuter(
                Nomi="MacBook Air M2",
                Protsessor="Apple M2 8-core",
                RAM="16 GB",
                Narx=1050.0,
                IshlabChiqaruvchiID=apple.ID,
            ),
        ]
        db.session.add_all(items)
        db.session.commit()


with app.app_context():
    db.create_all()
    boshlangich_malumot()


SHABLON = """
<!DOCTYPE html>
<html lang="uz">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Kompyuterlar bazasi</title>
  <style>
    body { margin:0; font-family:Arial,sans-serif; background:#eef2ff; color:#0f172a; }
    header { background:#1e3a8a; color:#fff; padding:20px; text-align:center; }
    .wrap { max-width:1040px; margin:20px auto; padding:0 16px; }
    .stats { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:12px; margin-bottom:16px; }
    .box, .card { background:#fff; border-radius:10px; padding:16px; box-shadow:0 2px 6px rgba(15,23,42,.08); margin-bottom:16px; }
    .box b { display:block; font-size:22px; color:#1e3a8a; margin-top:6px; }
    .grid2 { display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:16px; }
    input, select { width:100%; padding:10px; margin:6px 0 12px; border:1px solid #cbd5e1; border-radius:8px; box-sizing:border-box; }
    button, .btn { background:#1e3a8a; color:#fff; border:none; padding:9px 14px; border-radius:8px; cursor:pointer; text-decoration:none; display:inline-block; font-size:14px; }
    .btn-red { background:#dc2626; }
    .btn-gray { background:#64748b; }
    table { width:100%; border-collapse:collapse; margin-top:8px; }
    th, td { padding:9px; border-bottom:1px solid #e2e8f0; text-align:left; font-size:14px; }
    th { background:#eff6ff; }
    .err { background:#fee2e2; color:#991b1b; padding:12px; border-radius:8px; margin-bottom:14px; }
    .row-actions { display:flex; gap:6px; flex-wrap:wrap; }
    .row-actions form { display:inline; }
  </style>
</head>
<body>
  <header>
    <h1>Kompyuterlar va Ishlab chiqaruvchilar</h1>
    <p>Bog'langan jadvallar · PostgreSQL database</p>
  </header>
  <div class="wrap">
    {% if xato %}<div class="err">{{ xato }}</div>{% endif %}

    <div class="stats">
      <div class="box">Jami kompyuterlar<b>{{ jami_komp }}</b></div>
      <div class="box">O'rtacha narx<b>${{ ort_narx }}</b></div>
      <div class="box">Eng yuqori narx<b>${{ max_narx }}</b></div>
      <div class="box">Ishlab chiqaruvchilar<b>{{ jami_brand }}</b></div>
    </div>

    <div class="grid2">
      <div class="card">
        {% if tahrir_komp %}
          <h3>Kompyuterni tahrirlash (#{{ tahrir_komp.KompyuterID }})</h3>
          <form method="post" action="/kompyuter/yangilash/{{ tahrir_komp.KompyuterID }}">
            <label>Nomi</label>
            <input type="text" name="nomi" value="{{ tahrir_komp.Nomi }}" required />
            <label>Protsessor</label>
            <input type="text" name="protsessor" value="{{ tahrir_komp.Protsessor }}" required />
            <label>RAM</label>
            <input type="text" name="ram" value="{{ tahrir_komp.RAM }}" required />
            <label>Narx ($)</label>
            <input type="number" step="0.01" min="0" name="narx" value="{{ tahrir_komp.Narx }}" required />
            <label>Ishlab chiqaruvchi</label>
            <select name="brand_id" required>
              {% for b in brendlar %}
                <option value="{{ b.ID }}" {% if b.ID == tahrir_komp.IshlabChiqaruvchiID %}selected{% endif %}>{{ b.Nomi }}</option>
              {% endfor %}
            </select>
            <button type="submit">Saqlash</button>
            <a href="/" class="btn btn-gray">Bekor qilish</a>
          </form>
        {% else %}
          <h3>Yangi kompyuter qo'shish</h3>
          <form method="post" action="/kompyuter/qoshish">
            <label>Nomi</label>
            <input type="text" name="nomi" placeholder="Masalan: Acer Aspire 5" required />
            <label>Protsessor</label>
            <input type="text" name="protsessor" placeholder="Masalan: Intel Core i5-12450H" required />
            <label>RAM</label>
            <input type="text" name="ram" placeholder="Masalan: 16 GB" required />
            <label>Narx ($)</label>
            <input type="number" step="0.01" min="0" name="narx" placeholder="Masalan: 650" required />
            <label>Ishlab chiqaruvchi</label>
            <select name="brand_id" required>
              {% for b in brendlar %}
                <option value="{{ b.ID }}">{{ b.Nomi }}</option>
              {% endfor %}
            </select>
            <button type="submit">Bazaga yozish</button>
          </form>
        {% endif %}
      </div>

      <div class="card">
        <h3>Yangi ishlab chiqaruvchi qo'shish</h3>
        <form method="post" action="/brend/qoshish">
          <label>Ishlab chiqaruvchi nomi</label>
          <input type="text" name="brand_nomi" placeholder="Masalan: Dell yoki MSI" required />
          <button type="submit">Qo'shish</button>
        </form>

        <h4 style="margin-top:20px;">Ishlab chiqaruvchilar jadvali</h4>
        <table>
          <tr><th>ID</th><th>Nomi</th><th>Kompyuterlar</th><th>O'rtacha narx</th><th>Amal</th></tr>
          {% for st in brend_stat %}
            <tr>
              <td>{{ st.ID }}</td>
              <td>{{ st.Nomi }}</td>
              <td>{{ st.soni }}</td>
              <td>${{ "%.2f"|format(st.ort_narx) }}</td>
              <td>
                <form method="post" action="/brend/ochirish/{{ st.ID }}">
                  <button type="submit" class="btn btn-red">O'chirish</button>
                </form>
              </td>
            </tr>
          {% endfor %}
        </table>
      </div>
    </div>

    <div class="card">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
        <h3 style="margin:0;">Kompyuterlar ro'yxati</h3>
        <a href="/eksport" class="btn btn-gray">CSV (Excel) yuklash</a>
      </div>

      <form method="get" action="/" style="margin-top:12px;">
        <div class="grid2">
          <input type="text" name="q" value="{{ q }}" placeholder="Nomi yoki protsessor bo'yicha qidirish" />
          <select name="brand_id">
            <option value="">Barcha ishlab chiqaruvchilar</option>
            {% for b in brendlar %}
              <option value="{{ b.ID }}" {% if brand_id == b.ID|string %}selected{% endif %}>{{ b.Nomi }}</option>
            {% endfor %}
          </select>
        </div>
        <button type="submit">Filtrlash</button>
        <a href="/" class="btn btn-gray">Tozalash</a>
      </form>

      <table>
        <tr>
          <th>KompyuterID</th><th>Nomi</th><th>Protsessor</th><th>RAM</th>
          <th>Ishlab chiqaruvchi</th><th>Narx</th><th>Amallar</th>
        </tr>
        {% for k in kompyuterlar %}
          <tr>
            <td>{{ k.KompyuterID }}</td>
            <td><b>{{ k.Nomi }}</b></td>
            <td>{{ k.Protsessor }}</td>
            <td>{{ k.RAM }}</td>
            <td>{{ k.ishlab_chiqaruvchi.Nomi }}</td>
            <td>${{ "%.2f"|format(k.Narx) }}</td>
            <td>
              <div class="row-actions">
                <a href="/?edit_id={{ k.KompyuterID }}" class="btn btn-gray">Tahrir</a>
                <form method="post" action="/kompyuter/ochirish/{{ k.KompyuterID }}">
                  <button type="submit" class="btn btn-red">O'chirish</button>
                </form>
              </div>
            </td>
          </tr>
        {% else %}
          <tr><td colspan="7">Ma'lumot topilmadi.</td></tr>
        {% endfor %}
      </table>
    </div>
  </div>
</body>
</html>
"""


@app.route("/")
def bosh_sahifa():
    q = request.args.get("q", "").strip()
    brand_id = request.args.get("brand_id", "").strip()
    edit_id = request.args.get("edit_id", "").strip()
    xato = request.args.get("xato", "").strip()

    brendlar = IshlabChiqaruvchi.query.order_by(IshlabChiqaruvchi.Nomi).all()
    so = Kompyuter.query.join(IshlabChiqaruvchi)

    if q:
        so = so.filter(
            db.or_(
                Kompyuter.Nomi.ilike(f"%{q}%"),
                Kompyuter.Protsessor.ilike(f"%{q}%"),
                IshlabChiqaruvchi.Nomi.ilike(f"%{q}%"),
            )
        )
    if brand_id.isdigit():
        so = so.filter(Kompyuter.IshlabChiqaruvchiID == int(brand_id))

    kompyuterlar = so.order_by(Kompyuter.KompyuterID.desc()).all()

    jami_komp = db.session.query(func.count(Kompyuter.KompyuterID)).scalar() or 0
    ort_narx = db.session.query(func.avg(Kompyuter.Narx)).scalar() or 0
    max_narx = db.session.query(func.max(Kompyuter.Narx)).scalar() or 0
    jami_brand = db.session.query(func.count(IshlabChiqaruvchi.ID)).scalar() or 0

    brend_stat = (
        db.session.query(
            IshlabChiqaruvchi.ID,
            IshlabChiqaruvchi.Nomi,
            func.count(Kompyuter.KompyuterID).label("soni"),
            func.coalesce(func.avg(Kompyuter.Narx), 0).label("ort_narx"),
        )
        .outerjoin(Kompyuter, IshlabChiqaruvchi.ID == Kompyuter.IshlabChiqaruvchiID)
        .group_by(IshlabChiqaruvchi.ID, IshlabChiqaruvchi.Nomi)
        .order_by(IshlabChiqaruvchi.Nomi)
        .all()
    )

    tahrir_komp = db.session.get(Kompyuter, int(edit_id)) if edit_id.isdigit() else None

    return render_template_string(
        SHABLON,
        kompyuterlar=kompyuterlar,
        brendlar=brendlar,
        brend_stat=brend_stat,
        jami_komp=jami_komp,
        ort_narx=f"{float(ort_narx):.2f}",
        max_narx=f"{float(max_narx):.2f}",
        jami_brand=jami_brand,
        q=q,
        brand_id=brand_id,
        tahrir_komp=tahrir_komp,
        xato=xato,
    )


@app.route("/kompyuter/qoshish", methods=["POST"])
def kompyuter_qoshish():
    nomi = request.form.get("nomi", "").strip()
    protsessor = request.form.get("protsessor", "").strip()
    ram = request.form.get("ram", "").strip()
    brand_id = request.form.get("brand_id", "").strip()
    try:
        narx = float(request.form.get("narx", "0"))
    except ValueError:
        return redirect(url_for("bosh_sahifa", xato="Narx noto'g'ri kiritildi."))

    if not nomi or not protsessor or not ram or not brand_id.isdigit() or narx < 0:
        return redirect(url_for("bosh_sahifa", xato="Barcha maydonlarni to'g'ri to'ldiring."))

    db.session.add(
        Kompyuter(
            Nomi=nomi,
            Protsessor=protsessor,
            RAM=ram,
            Narx=narx,
            IshlabChiqaruvchiID=int(brand_id),
        )
    )
    db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/kompyuter/yangilash/<int:kid>", methods=["POST"])
def kompyuter_yangilash(kid):
    k = db.session.get(Kompyuter, kid)
    if k is None:
        return redirect(url_for("bosh_sahifa", xato="Kompyuter topilmadi."))

    nomi = request.form.get("nomi", "").strip()
    protsessor = request.form.get("protsessor", "").strip()
    ram = request.form.get("ram", "").strip()
    brand_id = request.form.get("brand_id", "").strip()
    try:
        narx = float(request.form.get("narx", "0"))
    except ValueError:
        return redirect(url_for("bosh_sahifa", xato="Narx noto'g'ri kiritildi."))

    if not nomi or not protsessor or not ram or not brand_id.isdigit() or narx < 0:
        return redirect(url_for("bosh_sahifa", xato="Maydonlar bo'sh bo'lmasin."))

    k.Nomi = nomi
    k.Protsessor = protsessor
    k.RAM = ram
    k.Narx = narx
    k.IshlabChiqaruvchiID = int(brand_id)
    db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/kompyuter/ochirish/<int:kid>", methods=["POST"])
def kompyuter_ochirish(kid):
    k = db.session.get(Kompyuter, kid)
    if k is not None:
        db.session.delete(k)
        db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/brend/qoshish", methods=["POST"])
def brend_qoshish():
    nomi = request.form.get("brand_nomi", "").strip()
    if not nomi:
        return redirect(url_for("bosh_sahifa", xato="Ishlab chiqaruvchi nomini kiriting."))
    db.session.add(IshlabChiqaruvchi(Nomi=nomi))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return redirect(url_for("bosh_sahifa", xato="Bu ishlab chiqaruvchi allaqachon bor."))
    return redirect(url_for("bosh_sahifa"))


@app.route("/brend/ochirish/<int:bid>", methods=["POST"])
def brend_ochirish(bid):
    b = db.session.get(IshlabChiqaruvchi, bid)
    if b is not None:
        if len(b.kompyuterlar) > 0:
            return redirect(
                url_for("bosh_sahifa", xato="Avval shu ishlab chiqaruvchiga tegishli kompyuterlarni o'chiring.")
            )
        db.session.delete(b)
        db.session.commit()
    return redirect(url_for("bosh_sahifa"))


@app.route("/eksport")
def eksport():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["KompyuterID", "Nomi", "Protsessor", "RAM", "Narx", "IshlabChiqaruvchiID", "IshlabChiqaruvchi"])
    for k in Kompyuter.query.join(IshlabChiqaruvchi).order_by(Kompyuter.KompyuterID).all():
        w.writerow([k.KompyuterID, k.Nomi, k.Protsessor, k.RAM, k.Narx, k.IshlabChiqaruvchiID, k.ishlab_chiqaruvchi.Nomi])
    return Response(
        "\ufeff" + buf.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=kompyuterlar.csv"},
    )
