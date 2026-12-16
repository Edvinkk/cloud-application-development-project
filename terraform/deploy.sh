#!/bin/bash

set -euo pipefail

# Get the EC2 instance ID and website URL from Terraform
instance=$(terraform -chdir=terraform output -raw instance_id)
url=$(terraform -chdir=terraform output -raw application_url)

# Get the S3 bucket configured in Terraform
bucket=$(jq -er '.backend.config.bucket' terraform/.terraform/terraform.tfstate)

# Give each deployment a unique file name
object="s3://$bucket/releases/$GITHUB_SHA-$GITHUB_RUN_ID-$GITHUB_RUN_ATTEMPT.tar.gz"

# Generate a checksum to verify the downloaded application
digest=$(sha256sum release.tar.gz | cut -d ' ' -f1)

# Wait for the EC2 instance to start
aws ec2 wait instance-running --instance-ids "$instance"

# Wait for the server to connect to AWS Systems Manager
for attempt in {1..60}; do
    status=$(aws ssm describe-instance-information \
        --filters "Key=InstanceIds,Values=$instance" \
        --query 'InstanceInformationList[0].PingStatus' \
        --output text)

    if [[ "$status" == "Online" ]]; then
        break
    fi

    sleep 5
done

if [[ "$status" != "Online" ]]; then
    echo "EC2 instance failed to connect to Systems Manager"
    exit 1
fi

# Upload the application build to S3
aws s3 cp release.tar.gz "$object" --only-show-errors

# Encode the installation script so it can be sent through Systems Manager
script=$(base64 -w 0 terraform/install.sh)

parameters=$(jq -n \
    --arg command "echo '$script' | base64 -d | bash -s -- '$object' '$digest' '$GITHUB_SHA'" \
    '{commands: [$command], executionTimeout: ["900"]}')

# Run the installation script on the EC2 instance
command_id=$(aws ssm send-command \
    --instance-ids "$instance" \
    --document-name AWS-RunShellScript \
    --parameters "$parameters" \
    --query Command.CommandId \
    --output text)

# Wait for the installation to finish
for attempt in {1..180}; do

    if result=$(aws ssm get-command-invocation \
        --command-id "$command_id" \
        --instance-id "$instance" 2>ssm-error.log); then

        status=$(jq -r '.Status' <<< "$result")

        case "$status" in
            Success)
                echo "Application installed successfully"
                break
                ;;

            Pending|InProgress|Delayed)
                ;;

            *)
                # Display the installation error in GitHub Actions
                jq -r '.Status, .StandardOutputContent, .StandardErrorContent' <<< "$result"
                exit 1
                ;;
        esac

    elif ! grep -q InvocationDoesNotExist ssm-error.log; then
        cat ssm-error.log
        exit 1
    fi

    sleep 5
done

if [[ "$status" != "Success" ]]; then
    echo "Deployment timed out"
    exit 1
fi

# Smoke test the deployed frontend
curl -fsS --max-time 20 "$url/" | grep -q 'id="root"'

# Check that the backend returns a list of vehicles
curl -fsS --max-time 20 "$url/api/vehicles" | jq -e 'type == "array"'

# Check that the correct Git commit was deployed
test "$(curl -fsS --max-time 20 "$url/release.txt")" = "$GITHUB_SHA"

# Display the website URL in the GitHub Actions summary
echo "### Vehicle tracker deployed to [$url]($url)" >> "$GITHUB_STEP_SUMMARY"