# ==========================================
# AI CLOUD TERRAFORM GENERATOR
# SECURITY ANALYZER
# ==========================================


def analyze_security(architecture):

    resources = architecture.get("resources", [])

    security_issues = []
    security_recommendations = []

    checked_resources = 0

    # --------------------------------------
    # CHECK EACH AWS RESOURCE
    # --------------------------------------

    for resource in resources:

        service = resource.get("service", "").lower().strip()

        name = resource.get("name", service)

        checked_resources += 1

        # ----------------------------------
        # 1. S3 SECURITY CHECK
        # ----------------------------------

        if service == "s3":

            if resource.get("public_access", False):

                security_issues.append({
                    "service": "S3",
                    "resource": name,
                    "risk": "High",
                    "issue": "S3 bucket allows public access.",
                    "recommendation": (
                        "Enable S3 Block Public Access settings "
                        "and review bucket policies."
                    )
                })

            if not resource.get("encryption", True):

                security_issues.append({
                    "service": "S3",
                    "resource": name,
                    "risk": "Medium",
                    "issue": "S3 bucket encryption is disabled.",
                    "recommendation": (
                        "Enable server-side encryption using "
                        "SSE-S3 or SSE-KMS."
                    )
                })

        # ----------------------------------
        # 2. EC2 SECURITY CHECK
        # ----------------------------------

        elif service == "ec2":

            open_ports = resource.get("open_ports", [])

            if isinstance(open_ports, list):

                if 22 in open_ports or "22" in open_ports:

                    security_issues.append({
                        "service": "EC2",
                        "resource": name,
                        "risk": "High",
                        "issue": "SSH port 22 is exposed.",
                        "recommendation": (
                            "Restrict SSH access to trusted IP addresses "
                            "or use AWS Systems Manager."
                        )
                    })

                if 3389 in open_ports or "3389" in open_ports:

                    security_issues.append({
                        "service": "EC2",
                        "resource": name,
                        "risk": "High",
                        "issue": "RDP port 3389 is exposed.",
                        "recommendation": (
                            "Restrict RDP access to trusted IP addresses "
                            "and consider Systems Manager."
                        )
                    })

                if 0 in open_ports or "0" in open_ports or "all" in open_ports:

                    security_issues.append({
                        "service": "EC2",
                        "resource": name,
                        "risk": "High",
                        "issue": "All-port access may be allowed.",
                        "recommendation": (
                            "Allow only the required application ports."
                        )
                    })

        # ----------------------------------
        # 3. RDS SECURITY CHECK
        # ----------------------------------

        elif service == "rds":

            if resource.get("publicly_accessible", False):

                security_issues.append({
                    "service": "RDS",
                    "resource": name,
                    "risk": "High",
                    "issue": "RDS database is publicly accessible.",
                    "recommendation": (
                        "Disable public accessibility and "
                        "use private subnets."
                    )
                })

            if not resource.get("storage_encrypted", True):

                security_issues.append({
                    "service": "RDS",
                    "resource": name,
                    "risk": "High",
                    "issue": "RDS storage encryption is disabled.",
                    "recommendation": (
                        "Enable encryption for RDS storage."
                    )
                })

        # ----------------------------------
        # 4. IAM SECURITY CHECK
        # ----------------------------------

        elif service == "iam":

            if resource.get("admin_access", False):

                security_issues.append({
                    "service": "IAM",
                    "resource": name,
                    "risk": "High",
                    "issue": "IAM resource has administrator access.",
                    "recommendation": (
                        "Follow the principle of least privilege."
                    )
                })

            if resource.get("wildcard_permissions", False):

                security_issues.append({
                    "service": "IAM",
                    "resource": name,
                    "risk": "High",
                    "issue": "IAM policy contains wildcard permissions.",
                    "recommendation": (
                        "Replace wildcard permissions with "
                        "specific required actions and resources."
                    )
                })

        # ----------------------------------
        # 5. SECURITY GROUP CHECK
        # ----------------------------------

        elif service in ["security_group", "security-group", "sg"]:

            if resource.get("allows_all_traffic", False):

                security_issues.append({
                    "service": "Security Group",
                    "resource": name,
                    "risk": "High",
                    "issue": "Security Group allows unrestricted traffic.",
                    "recommendation": (
                        "Restrict inbound traffic to required "
                        "ports and trusted IP addresses."
                    )
                })

    # --------------------------------------
    # CALCULATE SECURITY RISK
    # --------------------------------------

    high_risks = sum(
        1 for issue in security_issues
        if issue["risk"] == "High"
    )

    medium_risks = sum(
        1 for issue in security_issues
        if issue["risk"] == "Medium"
    )

    low_risks = sum(
        1 for issue in security_issues
        if issue["risk"] == "Low"
    )

    if high_risks > 0:

        overall_risk = "High"

    elif medium_risks > 0:

        overall_risk = "Medium"

    else:

        overall_risk = "Low"

    # --------------------------------------
    # FINAL SECURITY REPORT
    # --------------------------------------

    return {

        "overall_risk": overall_risk,

        "checked_resources": checked_resources,

        "total_issues": len(security_issues),

        "high_risks": high_risks,

        "medium_risks": medium_risks,

        "low_risks": low_risks,

        "security_issues": security_issues,

        "recommendations": [
            issue["recommendation"]
            for issue in security_issues
        ],

        "status": (
            "Security issues detected"
            if security_issues
            else "No issues detected by configured checks"
        )
    }


# ==========================================
# TESTING
# ==========================================

if __name__ == "__main__":

    test_architecture = {

        "region": "ap-south-1",

        "resources": [

            {
                "service": "s3",
                "name": "student_bucket",
                "public_access": True,
                "encryption": False
            },

            {
                "service": "ec2",
                "name": "web_server",
                "open_ports": [22, 3389]
            },

            {
                "service": "rds",
                "name": "student_database",
                "publicly_accessible": True,
                "storage_encrypted": False
            },

            {
                "service": "iam",
                "name": "admin_role",
                "admin_access": True,
                "wildcard_permissions": True
            },

            {
                "service": "security_group",
                "name": "web_security_group",
                "allows_all_traffic": True
            }

        ]
    }

    report = analyze_security(test_architecture)

    print("\n========== SECURITY ANALYSIS ==========\n")

    print("Overall Security Risk:", report["overall_risk"])

    print("Resources Checked:", report["checked_resources"])

    print("Total Issues:", report["total_issues"])

    print("High Risks:", report["high_risks"])

    print("Medium Risks:", report["medium_risks"])

    print("\nSecurity Issues:\n")

    for issue in report["security_issues"]:

        print("Service:", issue["service"])

        print("Resource:", issue["resource"])

        print("Risk:", issue["risk"])

        print("Issue:", issue["issue"])

        print("Recommendation:", issue["recommendation"])

        print("----------------------------------")

    print("\nStatus:", report["status"])

    print("\n=======================================")