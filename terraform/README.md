# App Platform deployment

This configuration deploys the containerized web application to DigitalOcean
App Platform. Serverless Inference itself is consumed as an API and does not
require a Terraform-managed GPU or model endpoint.

## Prerequisites

- The application pushed to a GitHub repository that App Platform can access.
- A DigitalOcean API token exported as `DIGITALOCEAN_TOKEN`.
- A model access key scoped to the configured inference model.

## Deploy

```bash
cp terraform.tfvars.example terraform.tfvars
export DIGITALOCEAN_TOKEN="your-control-plane-api-token"
export TF_VAR_inference_key="your-model-access-key"
export TF_VAR_app_access_token="a-long-random-demo-code"

terraform init
terraform plan
terraform apply
```

After deployment, retrieve the URL:

```bash
terraform output -raw app_url
```

Remove the application when the demo is no longer needed:

```bash
terraform destroy
```

## Secret-handling warning

Terraform records resource arguments in its state, including values marked
`sensitive`. Use an encrypted remote backend with restricted access for shared
or long-lived deployments. Never commit `terraform.tfvars` or state files.

For a production application, consider managing the App Platform secret outside
Terraform or integrating a dedicated secrets manager.
