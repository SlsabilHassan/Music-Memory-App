from flask import Flask, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///music_memory.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    birth_year = db.Column(db.Integer, nullable=False)
    cultural_background = db.Column(db.String(120), nullable=False)
    remembered_artists = db.Column(db.Text, nullable=False)

    def __repr__(self):
        return f"<Patient {self.name}>"


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        birth_year = request.form.get("birth_year", "").strip()
        cultural_background = request.form.get("cultural_background", "").strip()
        remembered_artists = request.form.get("remembered_artists", "").strip()

        if name and birth_year and cultural_background and remembered_artists:
            patient = Patient(
                name=name,
                birth_year=int(birth_year),
                cultural_background=cultural_background,
                remembered_artists=remembered_artists,
            )
            db.session.add(patient)
            db.session.commit()
            return redirect(url_for("index"))

    patients = Patient.query.order_by(Patient.id.desc()).all()
    return render_template("index.html", patients=patients)


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
