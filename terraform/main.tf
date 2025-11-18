terraform {
  required_providers {
    yandex = {
      source = "yandex-cloud/yandex"
    }
    telegram = {
      source = "yi-jiayu/telegram"
      version = "0.3.1"
    }
  }
}

provider "yandex" {
  cloud_id  = var.cloud_id
  folder_id = var.folder_id
  zone      = "ru-central1-a"
  service_account_key_file = file("key.json") 
}

provider "telegram" {
  bot_token = var.tg_bot_key
}

resource "yandex_storage_bucket" "bucket" {
  bucket    = "exam-instructions"
  folder_id = var.folder_id
}

resource "yandex_storage_object" "file" {
  bucket     = yandex_storage_bucket.bucket.bucket
  key        = "instruction.json"
  source     = "instructions.json"
}

resource "yandex_function" "tgbot" {
  name        = "telegram-bot"
  description = "Telegram bot for exam questions"
  runtime     = "python312"
  entrypoint  = "handler.main"
  folder_id   = var.folder_id
  memory      = 128 
  execution_timeout = "30"

  user_hash = md5(filebase64("src.zip"))

  content {
    zip_filename = "src.zip"
  }

  service_account_id = "aje64eausiil0cts08bm"
}

resource "telegram_bot_webhook" "tg_bot_webhook" {
  url = "https://functions.yandexcloud.net/${yandex_function.tgbot.id}"
}