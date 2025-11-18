import logging
import json
import os
from utils import get_gpt_response, ocr_image
import requests
import tempfile
import time

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Глобальный словарь для отслеживания обработанных медиагрупп
processed_media_groups = {}

def main(event, context):
    """
    Обработчик для Yandex Cloud Functions
    """
    try:
        logger.info("Received event")
        
        # Парсим тело запроса от Telegram
        body = json.loads(event['body'])
        logger.info(f"Request body: {body}")
        
        # Проверяем что это сообщение от Telegram
        if 'message' not in body:
            return {'statusCode': 200, 'body': 'ok'}
            
        message = body['message']
        chat_id = message['chat']['id']
        
        # Обработка команды /start
        if 'text' in message and message['text'] == '/start':
            response_text = (
                " Я помогу ответить на экзаменационный вопрос по «Операционным системам».\n"
                "Присылайте вопрос — фото или текстом."
            )

        elif 'text' in message and message['text'] == '/help':
            response_text = (
                " Я помогу ответить на экзаменационный вопрос по «Операционным системам».\n"
                "Присылайте вопрос — фото или текстом."
            )
        
        # Обработка текстовых сообщений
        elif 'text' in message:
            question = message['text']
            logger.info(f"Processing text question: {question}")
            
            # Проверяем, является ли вопрос по операционным системам
            if is_os_question(question):
                response_text = get_gpt_response(question) or "Я не смог подготовить ответ на экзаменационный вопрос."
            else:
                response_text = "Я не могу понять вопрос.\nПришлите экзаменационный вопрос по «Операционным системам» — фото или текстом."
        
        # Обработка фотографий
        elif 'photo' in message:
            logger.info(f"Processing photo, number of photo variants: {len(message['photo'])}")
            
            # Проверяем, не является ли это альбомом из нескольких изображений
            if 'media_group_id' in message:
                media_group_id = message['media_group_id']
                current_time = time.time()
                
                # Проверяем, обрабатывали ли мы уже эту медиагруппу
                if media_group_id in processed_media_groups:
                    # Если прошло меньше 10 секунд с первого сообщения медиагруппы
                    if current_time - processed_media_groups[media_group_id] < 10:
                        logger.info(f"Skipping duplicate media group: {media_group_id}")
                        return {'statusCode': 200, 'body': 'ok'}
                    else:
                        # Удаляем старую запись если прошло больше 10 секунд
                        del processed_media_groups[media_group_id]
                
                # Сохраняем время первого сообщения медиагруппы
                processed_media_groups[media_group_id] = current_time
                
                # Очищаем старые записи
                for mg_id in list(processed_media_groups.keys()):
                    if current_time - processed_media_groups[mg_id] > 30:
                        del processed_media_groups[mg_id]
                
                response_text = "Я могу обработать только одну фотографию."
            
            else:
                try:
                    # Берем самую большую фотографию 
                    photo = message['photo'][-1]
                    file_id = photo['file_id']
                    logger.info(f"Selected photo file_id: {file_id}")
                    
                    # Получаем URL файла
                    file_info_url = f"https://api.telegram.org/bot{os.getenv('TELEGRAM_BOT_TOKEN')}/getFile?file_id={file_id}"
                    file_response = requests.get(file_info_url)
                    file_info = file_response.json()
                    
                    logger.info(f"File info response: {file_info}")
                    
                    if file_info.get('ok'):
                        file_path = file_info['result']['file_path']
                        file_url = f"https://api.telegram.org/file/bot{os.getenv('TELEGRAM_BOT_TOKEN')}/{file_path}"
                        
                        logger.info(f"Downloading image from: {file_url}")
                        
                        # Скачиваем изображение
                        image_response = requests.get(file_url)
                        
                        if image_response.status_code == 200:
                            # Сохраняем во временный файл
                            with tempfile.NamedTemporaryFile(delete=False, suffix='.jpg') as temp_file:
                                temp_file.write(image_response.content)
                                temp_path = temp_file.name
                            
                            logger.info(f"Image saved to: {temp_path}")
                            
                            # Распознаем текст
                            text = ocr_image(temp_path)
                            logger.info(f"OCR result: {text}")
                            
                            # Удаляем временный файл
                            os.unlink(temp_path)
                            
                            if text:
                                # Проверяем, является ли распознанный текст вопросом по ОС
                                if is_os_question(text):
                                    response_text = get_gpt_response(text) or "Я не смог подготовить ответ на экзаменационный вопрос."
                                else:
                                    response_text = "Я не могу понять вопрос.\nПришлите экзаменационный вопрос по «Операционным системам» — фото или текстом."
                            else:
                                response_text = "Я не могу обработать эту фотографию."
                        else:
                            response_text = "Я не могу обработать эту фотографию."
                    else:
                        response_text = "Я не могу обработать эту фотографию."
                        
                except Exception as e:
                    logger.error(f"Photo processing error: {str(e)}")
                    response_text = "Я не могу обработать эту фотографию."
        
        else:
            response_text = "Я могу обработать только текстовое сообщение или фотографию."
        
        # Отправляем ответ в Telegram
        telegram_url = f"https://api.telegram.org/bot{os.getenv('TELEGRAM_BOT_TOKEN')}/sendMessage"
        payload = {
            'chat_id': chat_id,
            'text': response_text
        }
        
        requests.post(telegram_url, json=payload)
        
        return {'statusCode': 200, 'body': 'ok'}
        
    except Exception as e:
        logger.error(f"Error: {str(e)}")
        return {'statusCode': 500, 'body': 'Internal Server Error'}