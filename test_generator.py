from backend.terraform_generator import (
    generate_terraform,
    save_terraform
)

# Sample AWS architecture
architecture = {

    "region": "ap-south-1",

    "resources": [

        {
            "service": "s3",
            "name": "my_test_bucket"
        },

        {
            "service": "ec2",
            "name": "my_test_instance"
        },

        {
            "service": "lambda",
            "name": "my_test_lambda"
        },

        {
            "service": "dynamodb",
            "name": "my_test_table"
        },

        {
            "service": "rds",
            "name": "my_test_database"
        }

    ]
}

# Generate Terraform code
terraform_code = generate_terraform(architecture)

# Save Terraform file
file_path = save_terraform(terraform_code)

print("Terraform code generated successfully!")

print("File location:", file_path)

print("\nGenerated Terraform Code:\n")

print(terraform_code)