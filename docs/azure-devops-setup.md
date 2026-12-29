# Azure DevOps setup

## Deploy the application

The Azure pipeline validates the backend, frontend and Terraform on `main`. To provision and deploy, run it manually on `main` with **Provision and deploy to Azure** selected. It creates a resource group, an S1 Linux App Service plan and separate Python and Node web apps. This incurs Azure charges. There is no automatic destroy stage.

Before running:

1. Install the Azure DevOps Terraform extension providing `TerraformInstaller@2`, and create an Azure Resource Manager service connection using a service principal secret or workload identity federation, with permissions to create and manage these resources.
2. The pipeline uses the existing Terraform state resource group `abhi-rg`, storage account `terraformstatefile3327za`, and container `terraformstate`, matching the Swagger frontend pipeline. Grant the service connection identity **Storage Blob Data Contributor** on that storage account. State storage is not created by this pipeline and must be retained between runs.
3. Replace the service connection and app-name placeholders in `azure-pipelines.yml`. App Service names must be globally unique. Keep a distinct state key for each application and environment; this app uses `ci-cd-selfheal.tfstate` so it does not share the Swagger frontend's state.
4. Create an Azure DevOps pipeline from `azure-pipelines.yml`. Review changes to the deployment variables and infrastructure before selecting the deployment parameter.

The frontend is built with the backend's Azure hostname, and the backend allows the frontend origin. The provisioned apps are publicly reachable and the backend defaults to demo mode. **CORS is not authentication**: protect both applications with appropriate authentication and network restrictions before configuring live credentials or using real pipeline data. Terraform manages the app settings shown in `infra/main.tf`; changes to those settings made only in the portal can be overwritten by a later deployment. Never commit credentials or Terraform state. Backend state is in-memory and is lost on restart.

## Connect to Azure DevOps

Create a PAT with the minimum pipeline and build read permissions needed for project discovery and run/log access. Set:

- `AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-org`
- `AZURE_DEVOPS_PROJECT=your-project`
- `AZURE_DEVOPS_PAT=your-pat`
- `AZURE_DEVOPS_API_VERSION=7.1`

Configure an Azure DevOps service hook for the run completion event and point it to `https://your-host/api/v1/webhooks/azure-devops`. Set `AZURE_DEVOPS_WEBHOOK_SECRET` and send the same value in `X-AzureDevOps-Webhook-Secret`, or restrict the endpoint through trusted ingress authentication.
