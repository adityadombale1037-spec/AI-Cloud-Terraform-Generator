from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
from pathlib import Path
from s3_handler import upload_to_s3

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_FOLDER = BASE_DIR / "uploads"

UPLOAD_FOLDER.mkdir(exist_ok=True)

app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "frontend"),
    static_folder=str(BASE_DIR / "frontend"),
    static_url_path="/static"
)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():

    if "diagram" not in request.files:
        return render_template("index.html", message="Please select an image.")

    file = request.files["diagram"]

    if file.filename == "":
        return render_template("index.html", message="No image selected.")

    if not allowed_file(file.filename):
        return render_template(
            "index.html",
            message="Only PNG, JPG, JPEG and WEBP files are allowed."
        )

    filename = secure_filename(file.filename)
    file_path = UPLOAD_FOLDER / filename

    # Save image locally
    file.save(file_path)

    # Upload image to AWS S3
    success = upload_to_s3(file_path)

    if success:
        message = f"Image uploaded successfully to AWS S3: {filename}"
    else:
        message = "Image saved locally, but S3 upload failed."

    return render_template(
        "index.html",
        message=message
    )


if __name__ == "__main__":
    app.run(debug=True)