variable "cloud_id" {
  type        = string
  description = "Идентификатор облака"
}

variable "folder_id" {
  type        = string
  description = "Идентификатор каталога"
}

variable "sa_key_file_path" {
  type        = string
  description = "Путь к ключу сервисного аккаунта с ролью admin"
  default     = "key.json"
}

variable "tg_bot_key" {
  type        = string
  description = "Токен telegram-бота"
}

variable "bucket_name" {
  type        = string
  description = "Название бакета, в котором находится объект с инструкцией к YandexGPT"
  default     = "exam-instructions"
}

variable "bucket_object_key" {
  type        = string
  description = "Ключ объекта, в котором написана инструкция к YandexGPT"
  default     = "instruction.json"
}