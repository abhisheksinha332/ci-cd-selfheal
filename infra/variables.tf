variable "resource_group_name" {
  description = "Resource group for the application."
  type        = string
}

variable "location" {
  description = "Azure region for the application."
  type        = string
  default     = "westeurope"
}

variable "app_service_plan_name" {
  description = "Name of the Linux App Service plan."
  type        = string
}

variable "backend_app_name" {
  description = "Globally unique backend App Service name."
  type        = string
}

variable "frontend_app_name" {
  description = "Globally unique frontend App Service name."
  type        = string
}
