import logging
import requests
from dotenv import load_dotenv
import os

# Загрузка переменных окружения из .env файла
load_dotenv()

# Получаем ключи из окружения
YANDEX_GPT_API_KEY = os.getenv('YANDEX_GPT_API_KEY')
YANDEX_OCR_API_KEY = os.getenv('YANDEX_OCR_API_KEY')

# Создание логгера
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)

def get_gpt_response(question):
    url = 'https://llm.api.cloud.yandex.net/foundationModels/v1/completion'
    
    headers = {
        'Authorization': f'Api-Key {YANDEX_GPT_API_KEY}',  
        'Content-Type': 'application/json'
    }
    
    data = {
        'modelUri': 'gpt://b1g3p6jj9k1f0p6criil/yandexgpt-lite/latest',
        'completionOptions': {
            'temperature': 0.7,
            'maxTokens': 150
        },
        'messages': [
            {
                'role': 'user',
                'text': question
            }
        ]
    }
    
    try:
        logger.info("Sending request to GPT API with data: %s", data)
        response = requests.post(url, json=data, headers=headers)
        logger.info(f"Received response code: {response.status_code}")
        logger.info(f"Response body: {response.text}")
        response.raise_for_status()  
        
        if response.status_code == 200:
            response_json = response.json()
            if 'result' in response_json and 'alternatives' in response_json['result']:
                alternatives = response_json['result']['alternatives']
                if len(alternatives) > 0:
                    logger.info("GPT response: %s", alternatives[0]['message']['text'])
                    return alternatives[0]['message']['text']
                else:
                    logger.error("No alternatives found in 'result'.")
            else:
                logger.error("No 'result' or 'alternatives' in response JSON.")
        else:
            logger.error(f"Error response from GPT API: {response.status_code}")
    except Exception as e:
        logger.error(f"Exception during GPT API request: {e}")
        logger.error(f"Request data: {data}")
    return None

def ocr_image(image_path):
    api_key = os.getenv('YANDEX_OCR_API_KEY')
    
    if not api_key:
        logger.error("YANDEX_OCR_API_KEY not set")
        return None
    
    url = 'https://vision.api.cloud.yandex.net/vision/v1/batchAnalyze'
    
    headers = {
        'Authorization': f'Api-Key {api_key}',
        'Content-Type': 'application/json'
    }
    
    # Правильный формат запроса
    data = {
        'folderId': 'b1g3p6jj9k1f0p6criil',  
        'analyze_specs': [{
            'features': [{
                'type': 'TEXT_DETECTION',
                'text_detection_config': {
                    'language_codes': ['ru', 'en'],  
                    'model': 'page' 
                }
            }],
            'mime_type': 'image/jpeg'
        }]
    }
    
    try:
        # Читаем изображение как binary
        with open(image_path, 'rb') as image_file:
            image_data = image_file.read()
        
        # Кодируем изображение в base64
        import base64
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        # Добавляем изображение в запрос
        data['analyze_specs'][0]['content'] = image_base64
        
        # Отправляем запрос
        response = requests.post(url, json=data, headers=headers)
        
        logger.info(f"OCR response status: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            logger.info(f"OCR full response: {result}")
            
            # Извлекаем текст из правильной структуры
            if (result.get('results') and 
                result['results'][0].get('results') and
                result['results'][0]['results'][0].get('textDetection') and
                result['results'][0]['results'][0]['textDetection'].get('pages')):
                
                pages = result['results'][0]['results'][0]['textDetection']['pages']
                full_text = ""
                
                # Собираем текст из всех блоков и строк
                for page in pages:
                    for block in page.get('blocks', []):
                        for line in block.get('lines', []):
                            for word in line.get('words', []):
                                full_text += word.get('text', '') + " "
                
                text = full_text.strip()
                logger.info(f"Extracted text: {text}")
                return text if text else None
            else:
                logger.error("No text found in OCR response structure")
                return None
        else:
            logger.error(f"OCR API error: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        logger.error(f"OCR exception: {e}")
        return None