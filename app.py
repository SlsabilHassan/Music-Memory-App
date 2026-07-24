import os
from datetime import datetime, timezone

from flask import Flask, abort, redirect, render_template, request, url_for
from flask_sqlalchemy import SQLAlchemy

from recommendation import recommend_for_patient
from similar_songs import find_similar_songs

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///music_memory.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

ALLOWED_REACTIONS = frozenset({"smiled", "calmer", "no_response", "negative"})
# Which reactions count as positive/negative when scoring future playlists.
POSITIVE_REACTIONS = frozenset({"smiled", "calmer"})
NEGATIVE_REACTIONS = frozenset({"negative"})

# Cache the generated playlist per patient so revisiting the page is instant
# (each playlist costs ~15 live API calls). Cleared whenever that patient gets
# a new reaction, so the feedback-based scoring always stays current.
_playlist_cache = {}


class Patient(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    birth_year = db.Column(db.Integer, nullable=False)
    cultural_background = db.Column(db.String(120), nullable=False)
    remembered_artists = db.Column(db.Text, nullable=False)

    def __repr__(self):
        return f"<Patient {self.name}>"


class Track(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    spotify_id = db.Column(db.String(64), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    artist = db.Column(db.String(200), nullable=False)
    release_year = db.Column(db.Integer, nullable=True)
    image_url = db.Column(db.Text, nullable=True)
    spotify_url = db.Column(db.Text, nullable=True)

    def __repr__(self):
        return f"<Track {self.title} — {self.artist}>"


class Response(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patient.id"), nullable=False)
    track_id = db.Column(db.Integer, db.ForeignKey("track.id"), nullable=False)
    reaction = db.Column(db.String(32), nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, default=lambda: datetime.now(timezone.utc)
    )

    patient = db.relationship(
        "Patient", backref=db.backref("responses", lazy=True)
    )
    track = db.relationship("Track", backref=db.backref("responses", lazy=True))

    def __repr__(self):
        return f"<Response {self.reaction} patient={self.patient_id}>"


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


@app.route("/playlist/<int:patient_id>")
def playlist(patient_id):
    patient = db.get_or_404(Patient, patient_id)
    songs = _playlist_cache.get(patient_id)
    if songs is None:
        positive_ids, negative_ids = past_reaction_ids(patient_id)
        songs = recommend_for_patient(
            patient, limit=10, positive_ids=positive_ids, negative_ids=negative_ids
        )
        _playlist_cache[patient_id] = songs
    return render_template("playlist.html", patient=patient, songs=songs)


def past_reaction_ids(patient_id):
    """
    Return (positive_ids, negative_ids) as sets of Spotify track IDs the
    caregiver has already reacted to for this patient. These let the
    recommendation engine bump previously-liked songs up and push
    previously-disliked songs down. A track's most recent reaction wins.
    """
    rows = (
        db.session.query(Track.spotify_id, Response.reaction)
        .join(Response, Response.track_id == Track.id)
        .filter(Response.patient_id == patient_id)
        .order_by(Response.created_at.asc())
        .all()
    )
    latest = {spotify_id: reaction for spotify_id, reaction in rows}
    positive_ids = {sid for sid, r in latest.items() if r in POSITIVE_REACTIONS}
    negative_ids = {sid for sid, r in latest.items() if r in NEGATIVE_REACTIONS}
    return positive_ids, negative_ids


@app.route("/playlist/<int:patient_id>/similar")
def similar_songs(patient_id):
    patient = db.get_or_404(Patient, patient_id)
    artist = request.args.get("artist", "").strip()
    title = request.args.get("title", "").strip()
    spotify_id = request.args.get("spotify_id", "").strip()
    if not artist or not title:
        abort(400, description="Missing seed song metadata.")

    songs = find_similar_songs(artist, title, spotify_id, limit=5)
    return render_template(
        "similar_songs_partial.html",
        patient=patient,
        songs=songs,
        seed_title=title,
    )


@app.route("/playlist/<int:patient_id>/react", methods=["POST"])
def react(patient_id):
    patient = db.get_or_404(Patient, patient_id)

    reaction = request.form.get("reaction", "").strip()
    if reaction not in ALLOWED_REACTIONS:
        abort(400, description="Invalid reaction.")

    spotify_id = request.form.get("spotify_id", "").strip()
    title = request.form.get("title", "").strip()
    artist = request.form.get("artist", "").strip()
    if not spotify_id or not title or not artist:
        abort(400, description="Missing track metadata.")

    release_year_raw = request.form.get("release_year", "").strip()
    release_year = int(release_year_raw) if release_year_raw else None
    image_url = request.form.get("image_url", "").strip() or None
    spotify_url = request.form.get("spotify_url", "").strip() or None

    track = Track.query.filter_by(spotify_id=spotify_id).first()
    if track is None:
        track = Track(
            spotify_id=spotify_id,
            title=title,
            artist=artist,
            release_year=release_year,
            image_url=image_url,
            spotify_url=spotify_url,
        )
        db.session.add(track)
        db.session.flush()

    response = Response(
        patient_id=patient.id,
        track_id=track.id,
        reaction=reaction,
    )
    db.session.add(response)
    db.session.commit()
    # New reaction changes the scoring, so drop the cached playlist.
    _playlist_cache.pop(patient_id, None)
    return redirect(url_for("playlist", patient_id=patient.id))


@app.route("/patient/<int:patient_id>/history")
def response_history(patient_id):
    patient = db.get_or_404(Patient, patient_id)
    responses = (
        Response.query.filter_by(patient_id=patient.id)
        .order_by(Response.created_at.desc())
        .all()
    )
    return render_template(
        "response_history.html", patient=patient, responses=responses
    )


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, port=port)
