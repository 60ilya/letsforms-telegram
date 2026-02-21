import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv('BOT_TOKEN')
API_BASE_URL = os.getenv('API_BASE_URL', 'http://192.168.0.1:8000/api')

class Config:
    BOT_TOKEN = BOT_TOKEN
    API_BASE_URL = API_BASE_URL