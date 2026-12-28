from flask import (
    Flask,
    render_template,
    request,
    session,
    send_file
)

from werkzeug.utils import secure_filename
from pathlib import Path
import os
import json
import re

from s3_handler import upload_to_s3
from cost_estimator import estimate_monthly_cost
from security_analyzer import analyze_security
from bedrock_handler import analyze_architecture
from terraform_generator import generate_terraform, save_terraform


BASE_DIR = Path(__file__).resolve().parent.parent

UPLOAD_FOLDER = BASE_DIR / "uploads"
GENERATED_FOLDER = BASE_DIR / "generated"

UPLOAD_FOLDER.mkdir(exist_ok=True)
GENERATED_FOLDER.mkdir(exist_ok=True)


app = Flask(
    __name__,
    template_folder=str(BASE_DIR / "frontend"),
    static_folder=str(BASE_DIR / "frontend"),
    static_url_path="/static"
)

app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "development-secret-change-before-deployment"
)

app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

ALLOWED_REGIONS = {
    "ap-south-1",
    "us-east-1",
    "us-west-2"
}


# ------------------------------------------
# SAMPLE ARCHITECTURE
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
                "requests": 1000000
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


# ------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------

def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def get_current_architecture():

    architecture = session.get("architecture")

    if architecture:
        return architecture

    return get_sample_architecture()


def validate_region(region):

    if region not in ALLOWED_REGIONS:
        raise ValueError("Invalid AWS region selected.")

    return region


# ------------------------------------------
# HOME
# ------------------------------------------

@app.route("/")
def home():

    return render_template(
        "index.html",
        architecture=session.get("architecture"),
        generated_code=session.get("generated_code")
    )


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

        message = "Image upload failed."

    return render_template(
        "index.html",
        message=message
    )


# ------------------------------------------
# AI ARCHITECTURE DETECTION
# ------------------------------------------

@app.route("/analyze", methods=["POST"])
def analyze():

    if "diagram" not in request.files:

        return render_template(
            "index.html",
            message="Please select an architecture image."
        )

    file = request.files["diagram"]

    if file.filename == "":

        return render_template(
            "index.html",
            message="Please select an image."
        )

    if not allowed_file(file.filename):

        return render_template(
            "index.html",
            message="Unsupported image format."
        )

    try:

        region = validate_region(
            request.form.get("region", "ap-south-1")
        )

        filename = secure_filename(file.filename)

        file_path = UPLOAD_FOLDER / filename

        file.save(file_path)

        # Upload image to S3
        try:
            upload_to_s3(file_path)
        except Exception as s3_error:
            print("S3 Upload Warning:", s3_error)

        # Mock mode is enabled until Bedrock invocation access works.
        architecture = analyze_architecture(
            str(file_path),
            region=region,
            mock_mode=True
        )

        session["architecture"] = architecture

        session.pop("generated_code", None)

        return render_template(
            "index.html",
            architecture=architecture,
            message="Architecture analysis completed successfully."
        )

    except Exception as error:

        print("Architecture Detection Error:", error)

        return render_template(
            "index.html",
            message=f"Architecture detection failed: {error}"
        )


# ------------------------------------------
# TERRAFORM GENERATION
# ------------------------------------------

@app.route("/generate", methods=["POST"])
def generate():

    try:

        architecture = session.get("architecture")

        if not architecture:

            return render_template(
                "index.html",
                message="Please analyze an architecture diagram first."
            )

        region = validate_region(
            architecture.get("region", "ap-south-1")
        )

        architecture["region"] = region

        terraform_code = generate_terraform(architecture)

        file_path = save_terraform(terraform_code)

        session["generated_code"] = terraform_code

        return render_template(
            "index.html",
            architecture=architecture,
            generated_code=terraform_code,
            message=f"Terraform generated successfully: {file_path.name}"
        )

    except Exception as error:

        print("Terraform Generation Error:", error)

        return render_template(
            "index.html",
            architecture=session.get("architecture"),
            message=f"Terraform generation failed: {error}"
        )


# ------------------------------------------
# DOWNLOAD TERRAFORM
# ------------------------------------------

@app.route("/download-terraform")
def download_terraform():

    file_path = GENERATED_FOLDER / "main.tf"

    if not file_path.exists():

        return render_template(
            "index.html",
            message="Generate Terraform before downloading."
        )

    return send_file(
        file_path,
        as_attachment=True,
        download_name="main.tf"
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

        region = validate_region(
            request.form.get("region", "ap-south-1")
        )

        architecture = get_current_architecture()
        architecture["region"] = region

        result = estimate_monthly_cost(
            architecture,
            budget=budget
        )

        return render_template(
            "index.html",
            architecture=session.get("architecture"),
            generated_code=session.get("generated_code"),
            cost_result=result
        )

    except ValueError as error:

        return render_template(
            "index.html",
            error=str(error),
            architecture=session.get("architecture")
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

        architecture = get_current_architecture()

        result = analyze_security(architecture)

        return render_template(
            "index.html",
            architecture=session.get("architecture"),
            generated_code=session.get("generated_code"),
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