import json
import os
import boto3
from botocore.exceptions import ClientError, BotoCoreError


def get_mock_architecture(region="ap-south-1"):
    """
    Sample architecture for development and testing.
    """

    return {
        "region": region,
        "resources": [
            {
                "service": "s3",
                "name": "student_bucket",
                "storage_gb": 50,
                "public_access": False,
                "encryption": True
            },
            {
                "service": "ec2",
                "name": "web_server",
                "instance_type": "t2.micro",
                "count": 1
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
            }
        ],
        "connections": [
            {
                "source": "web_server",
                "target": "backend_function"
            },
            {
                "source": "backend_function",
                "target": "student_database"
            },
            {
                "source": "backend_function",
                "target": "student_bucket"
            }
        ]
    }


def analyze_architecture(image_path, region="ap-south-1", mock_mode=True):
    """
    Analyze an AWS architecture diagram.

    Mock mode is used for testing.
    Real mode uses Amazon Bedrock Nova Pro.
    """

    if mock_mode:
        architecture = get_mock_architecture(region)
        architecture["analysis_mode"] = "MOCK"
        architecture["message"] = (
            "Sample architecture returned. "
            "Real AI image analysis is not enabled."
        )
        return architecture

    if not os.path.exists(image_path):
        raise FileNotFoundError("Architecture image not found.")

    with open(image_path, "rb") as image_file:
        image_bytes = image_file.read()

    image_extension = os.path.splitext(image_path)[1].lower()

    image_format_map = {
        ".png": "png",
        ".jpg": "jpeg",
        ".jpeg": "jpeg",
        ".webp": "webp"
    }

    image_format = image_format_map.get(image_extension)

    if not image_format:
        raise ValueError("Unsupported image format.")

    prompt = """
    Analyze this AWS cloud architecture diagram.

    Identify all visible AWS services and their connections.

    Return ONLY valid JSON in this structure:

    {
      "region": "ap-south-1",
      "resources": [
        {
          "service": "s3",
          "name": "student_bucket"
        }
      ],
      "connections": [
        {
          "source": "service_name",
          "target": "service_name"
        }
      ]
    }

    Supported services:
    s3, ec2, lambda, dynamodb, rds, vpc, security_group.

    Do not invent services that are not visible.
    Use simple Terraform-compatible resource names.
    """

    try:
        session = boto3.Session()
        bedrock = session.client(
            "bedrock-runtime",
            region_name=region
        )

        response = bedrock.converse(
            modelId="apac.amazon.nova-pro-v1:0",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"text": prompt},
                        {
                            "image": {
                                "format": image_format,
                                "source": {
                                    "bytes": image_bytes
                                }
                            }
                        }
                    ]
                }
            ],
            inferenceConfig={
                "maxTokens": 2000,
                "temperature": 0.1
            }
        )

        response_text = response["output"]["message"]["content"][0]["text"]

        cleaned_text = response_text.strip()

        if cleaned_text.startswith("```"):
            cleaned_text = cleaned_text.split("\n", 1)[1]
            cleaned_text = cleaned_text.rsplit("```", 1)[0].strip()

        architecture = json.loads(cleaned_text)

        if not isinstance(architecture, dict):
            raise ValueError("Invalid architecture response.")

        if not isinstance(architecture.get("resources"), list):
            raise ValueError("Resources must be a list.")

        if not isinstance(architecture.get("connections", []), list):
            raise ValueError("Connections must be a list.")

        architecture["region"] = region
        architecture["analysis_mode"] = "BEDROCK"

        return architecture

    except (ClientError, BotoCoreError) as error:
        raise RuntimeError(
            f"Amazon Bedrock analysis failed: {error}"
        ) from error

    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise RuntimeError(
            f"Invalid response from AI model: {error}"
        ) from error