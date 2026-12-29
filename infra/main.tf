terraform {
  required_version = ">= 1.5.0, < 2.0.0"

  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.60.0"
    }
  }

  backend "azurerm" {}
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "app" {
  name     = var.resource_group_name
  location = var.location
}

resource "azurerm_service_plan" "app" {
  name                = var.app_service_plan_name
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  os_type             = "Linux"
  sku_name            = "S1"
}

resource "azurerm_linux_web_app" "backend" {
  name                = var.backend_app_name
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  service_plan_id     = azurerm_service_plan.app.id
  https_only          = true

  site_config {
    always_on          = true
    app_command_line   = "python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"
    websockets_enabled = true

    application_stack {
      python_version = "3.12"
    }
  }

  app_settings = {
    APP_ENV                             = "production"
    AUTO_HEAL_ENABLED                   = "false"
    DEMO_MODE                           = "true"
    FRONTEND_ORIGIN                     = "https://${azurerm_linux_web_app.frontend.default_hostname}"
    SCM_DO_BUILD_DURING_DEPLOYMENT      = "true"
    WEBSITES_ENABLE_APP_SERVICE_STORAGE = "false"
  }
}

resource "azurerm_linux_web_app" "frontend" {
  name                = var.frontend_app_name
  location            = azurerm_resource_group.app.location
  resource_group_name = azurerm_resource_group.app.name
  service_plan_id     = azurerm_service_plan.app.id
  https_only          = true

  site_config {
    always_on        = true
    app_command_line = "pm2 serve /home/site/wwwroot --no-daemon --spa"

    application_stack {
      node_version = "22-lts"
    }
  }

  app_settings = {
    WEBSITE_RUN_FROM_PACKAGE            = "1"
    WEBSITES_ENABLE_APP_SERVICE_STORAGE = "false"
  }
}

output "backend_url" {
  value = "https://${azurerm_linux_web_app.backend.default_hostname}"
}

output "frontend_url" {
  value = "https://${azurerm_linux_web_app.frontend.default_hostname}"
}
