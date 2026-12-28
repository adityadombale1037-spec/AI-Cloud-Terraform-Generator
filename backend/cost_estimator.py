from datetime import datetime


# -------------------------------------------------
# AWS MONTHLY COST ESTIMATOR
# -------------------------------------------------

# Illustrative pricing assumptions in USD.
# These are NOT live AWS prices.
# Update these values according to the AWS region
# and current AWS Pricing Calculator.

AWS_PRICES = {
    "ec2": {
        "name": "Amazon EC2",
        "hourly_price": 0.013,
        "description": "1 t3.micro instance running 24/7"
    },

    "s3": {
        "name": "Amazon S3",
        "storage_price": 0.025,
        "description": "Storage cost per GB per month"
    },

    "lambda": {
        "name": "AWS Lambda",
        "request_price": 0.20,
        "description": "Estimated cost per million requests"
    },

    "dynamodb": {
        "name": "Amazon DynamoDB",
        "description": "On-demand read/write usage estimate"
    },

    "rds": {
        "name": "Amazon RDS",
        "hourly_price": 0.035,
        "description": "1 small database instance running 24/7"
    },

    "vpc": {
        "name": "Amazon VPC",
        "monthly_price": 0,
        "description": "Basic VPC resource"
    },

    "security_group": {
        "name": "Security Group",
        "monthly_price": 0,
        "description": "Basic security group"
    }
}


HOURS_PER_MONTH = 730

# Example conversion rate. Update before using for
# financial decisions.
USD_TO_INR = 86.5


def calculate_resource_cost(resource):

    service = resource.get("service", "").lower().strip()

    if service not in AWS_PRICES:
        return None

    price_data = AWS_PRICES[service]

    cost = 0

    # EC2 cost
    if service == "ec2":

        instance_count = int(resource.get("count", 1))

        hourly_price = resource.get(
            "hourly_price",
            price_data["hourly_price"]
        )

        cost = (
            hourly_price
            * HOURS_PER_MONTH
            * instance_count
        )

    # S3 cost
    elif service == "s3":

        storage_gb = float(resource.get("storage_gb", 10))

        storage_price = resource.get(
            "storage_price",
            price_data["storage_price"]
        )

        cost = storage_gb * storage_price

    # Lambda cost
    elif service == "lambda":

        requests = float(resource.get("requests_per_month", 100000))

        cost = (
            requests / 1000000
        ) * price_data["request_price"]

    # DynamoDB cost
    elif service == "dynamodb":

        read_requests = float(
            resource.get("read_requests", 100000)
        )

        write_requests = float(
            resource.get("write_requests", 100000)
        )

        read_cost = (read_requests / 1000000) * 0.25
        write_cost = (write_requests / 1000000) * 1.25

        cost = read_cost + write_cost

    # RDS cost
    elif service == "rds":

        instance_count = int(resource.get("count", 1))

        hourly_price = resource.get(
            "hourly_price",
            price_data["hourly_price"]
        )

        cost = (
            hourly_price
            * HOURS_PER_MONTH
            * instance_count
        )

    # VPC and Security Group
    elif service in ["vpc", "security_group"]:

        cost = price_data["monthly_price"]

    return {
        "service": service,
        "name": resource.get(
            "name",
            price_data["name"]
        ),
        "description": price_data["description"],
        "monthly_cost_usd": round(cost, 4)
    }


def estimate_monthly_cost(architecture, budget=None):

    resources = architecture.get("resources", [])

    cost_breakdown = []

    total_cost = 0

    for resource in resources:

        result = calculate_resource_cost(resource)

        if result is not None:

            cost_breakdown.append(result)

            total_cost += result["monthly_cost_usd"]

    total_cost = round(total_cost, 2)

    total_cost_inr = round(
        total_cost * USD_TO_INR,
        2
    )

    budget_status = "Not provided"

    if budget is not None:

        budget = float(budget)

        if total_cost_inr <= budget:
            budget_status = "Within Budget"
        else:
            budget_status = "Over Budget"

    return {
        "region": architecture.get(
            "region",
            "ap-south-1"
        ),

        "currency": "USD",

        "cost_breakdown": cost_breakdown,

        "total_monthly_cost_usd": total_cost,

        "total_monthly_cost_inr": total_cost_inr,

        "budget_inr": budget,

        "budget_status": budget_status,

        "assumptions": [
            "EC2 and RDS are assumed to run 730 hours per month.",
            "S3 storage is assumed to be 10 GB unless specified.",
            "Lambda and DynamoDB costs depend on usage.",
            "Basic VPC and Security Group charges are assumed to be zero.",
            "Data transfer, backups, taxes and additional AWS charges are excluded.",
            "Prices are illustrative estimates, not live AWS prices."
        ],

        "generated_at": datetime.now().isoformat()
    }


# -------------------------------------------------
# TESTING
# -------------------------------------------------

if __name__ == "__main__":

    test_architecture = {

        "region": "ap-south-1",

        "resources": [

            {
                "service": "s3",
                "name": "student_bucket",
                "storage_gb": 50
            },

            {
                "service": "ec2",
                "name": "web_server",
                "count": 1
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
                "name": "main_database"
            },

            {
                "service": "vpc",
                "name": "main_vpc"
            },

            {
                "service": "security_group",
                "name": "web_security_group"
            }
        ]
    }

    result = estimate_monthly_cost(
        test_architecture,
        budget=10000
    )

    print("\n========== AWS COST ESTIMATE ==========\n")

    print("AWS Region:", result["region"])

    print("\nCost Breakdown:")

    for item in result["cost_breakdown"]:

        print(
            f"{item['name']}: "
            f"${item['monthly_cost_usd']}/month"
        )

    print("\nTotal Monthly Cost (USD): $",
          result["total_monthly_cost_usd"])

    print("Total Monthly Cost (INR): ₹",
          result["total_monthly_cost_inr"])

    print("\nBudget Status:", result["budget_status"])

    print("\n=======================================")