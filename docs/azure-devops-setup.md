# Azure DevOps setup

Create a PAT with the minimum pipeline and build read permissions needed for project discovery and run/log access. Set:

- `AZURE_DEVOPS_ORG_URL=https://dev.azure.com/your-org`
- `AZURE_DEVOPS_PROJECT=your-project`
- `AZURE_DEVOPS_PAT=your-pat`
- `AZURE_DEVOPS_API_VERSION=7.1`

Configure an Azure DevOps service hook for the run completion event and point it to `https://your-host/api/v1/webhooks/azure-devops`. Set `AZURE_DEVOPS_WEBHOOK_SECRET` and send the same value in `X-AzureDevOps-Webhook-Secret`, or restrict the endpoint through trusted ingress authentication.
