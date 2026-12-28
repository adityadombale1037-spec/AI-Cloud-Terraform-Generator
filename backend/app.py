from flask import Flask, render_template, request
from werkzeug.utils import secure_filename
from pathlib import Path

from s3_handler import upload_to_s3
from cost_estimator import estimate_monthly_cost
from security_analyzer import analyze_security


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
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}


# ------------------------------------------
# SAMPLE ARCHITECTURE FOR TESTING
# ------------------------------------------

def get_sample_architecture():

    return {
        "region": "ap-south-1",

        "resources": [

            {
                "service": "s3",
                "name": "student_bucket",
                "storage_gb": 50,
                "public_access": True,
                "encryption": False
            },

            {
                "service": "ec2",
                "name": "web_server",
                "count": 1,
                "open_ports": [22, 3389]
            },

            {
                "service": "lambda",
                "name": "backend_function",
                "requests_per_month": 1000000
            },

            {
                "service": "dynamodb",
                "name": "student_database",
                "read_requests": 500000,
                "write_requests": 200000
            },

            {
                "service": "rds",
                "name": "main_database",
                "publicly_accessible": True,
                "storage_encrypted": False
            },

            {
                "service": "vpc",
                "name": "main_vpc"
            },

            {
                "service": "security_group",
                "name": "web_security_group",
                "allows_all_traffic": True
            },

            {
                "service": "iam",
                "name": "application_role",
                "admin_access": True,
                "wildcard_permissions": True
            }
        ]
    }


def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


# ------------------------------------------
# HOME PAGE
# ------------------------------------------

@app.route("/")
def home():

    return render_template("index.html")


# ------------------------------------------
# IMAGE UPLOAD
# ------------------------------------------

@app.route("/upload", methods=["POST"])
def upload():

    if "diagram" not in request.files:

        return render_template(
            "index.html",
            message="Please select an image."
        )

    file = request.files["diagram"]

    if file.filename == "":

        return render_template(
            "index.html",
            message="No image selected."
        )

    if not allowed_file(file.filename):

        return render_template(
            "index.html",
            message="Only PNG, JPG, JPEG and WEBP files are allowed."
        )

    filename = secure_filename(file.filename)

    if not filename:

        return render_template(
            "index.html",
            message="Invalid filename."
        )

    file_path = UPLOAD_FOLDER / filename

    try:

        file.save(file_path)

        success = upload_to_s3(file_path)

        if success:

            message = f"Image uploaded successfully to AWS S3: {filename}"

        else:

            message = "Image saved locally, but S3 upload failed."

    except Exception as error:

        print("Upload Error:", error)

        message = "An error occurred while uploading the image."

    return render_template(
        "index.html",
        message=message
    )


# ------------------------------------------
# COST ESTIMATOR
# ------------------------------------------

@app.route("/estimate", methods=["POST"])
def estimate():

    try:

        budget = float(request.form.get("budget", 0))

        if budget <= 0:

            raise ValueError("Budget must be greater than zero.")

        region = request.form.get(
            "region",
            "ap-south-1"
        )

        architecture = get_sample_architecture()
        architecture["region"] = region

        result = estimate_monthly_cost(
            architecture,
            budget=budget
        )

        return render_template(
            "index.html",
            cost_result=result
        )

    except ValueError as error:

        return render_template(
            "index.html",
            error=str(error)
        )

    except Exception as error:

        print("Cost Estimation Error:", error)

        return render_template(
            "index.html",
            error="Unable to calculate estimated cost."
        )


# ------------------------------------------
# SECURITY ANALYZER
# ------------------------------------------

@app.route("/security", methods=["POST"])
def security():

    try:

        architecture = get_sample_architecture()

        result = analyze_security(architecture)

        return render_template(
            "index.html",
            security_result=result
        )

    except Exception as error:

        print("Security Analysis Error:", error)

        return render_template(
            "index.html",
            security_error="Unable to perform security analysis."
        )


# ------------------------------------------
# FILE SIZE ERROR
# ------------------------------------------

@app.errorhandler(413)
def file_too_large(error):

    return render_template(
        "index.html",
        message="File is too large. Maximum allowed size is 10 MB."
    ), 413


# ------------------------------------------
# RUN APPLICATION
# ------------------------------------------

if __name__ == "__main__":

    app.run(debug=True)