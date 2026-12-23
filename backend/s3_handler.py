import boto3
from pathlib import Path

BUCKET_NAME = "aditya-ai-terraform-generator-2026"
REGION = "ap-south-1"

s3_client = boto3.client(
    "s3",
    region_name=REGION
)


def upload_to_s3(file_path):

    file_path = Path(file_path)
    file_name = file_path.name

    try:
        s3_client.upload_file(
            str(file_path),
            BUCKET_NAME,
            f"architecture-diagrams/{file_name}"
        )

        print("Image uploaded successfully to S3!")

        return True

    except Exception as error:

        print("S3 Upload Error:", error)

        return False