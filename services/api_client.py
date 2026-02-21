import aiohttp
import logging
import time
from typing import Optional, Dict, Any
from config import Config

logger = logging.getLogger(__name__)


class APIClient:
    def __init__(self):
        self.base_url = Config.API_BASE_URL
        self.session = None
        self.user_tokens = {}  # {user_id: {'access': token, 'refresh': token}}
    
    async def get_session(self) -> aiohttp.ClientSession:
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def close(self):
        if self.session:
            await self.session.close()
    
    async def authenticate_user(self, telegram_user_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Универсальная авторизация для сайта и бота
        """
        try:
            session = await self.get_session()
            
            # Формируем минимальные данные
            auth_data = {
                'id': telegram_user_data['id'],
                'first_name': telegram_user_data.get('first_name', ''),
                'username': telegram_user_data.get('username', ''),
            }
            
            url = f"{self.base_url}/auth/"
            logger.info(f"Auth request to: {url}")
            
            async with session.post(url, json=auth_data) as response:
                if response.status == 200:
                    result = await response.json()
                    logger.info(result)
                    
                    if result.get('success'):
                        user_id = telegram_user_data['id']
                        self.user_tokens[user_id] = {
                            'access': result['tokens']['access'],
                            'refresh': result['tokens']['refresh']
                        }
                        logger.info(f"✅ User {user_id} authenticated")
                        return result
                
                logger.error(f"Auth failed: {response.status}")
                return None
                
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return None
    
    async def get_form(self, hash: str, user_id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """
        Получить информацию о форме
        """
        try:
            session = await self.get_session()
            
            headers = {}
            if user_id and user_id in self.user_tokens:
                access_token = self.user_tokens[user_id]['access']
                headers['Authorization'] = f"Bearer {access_token}"
            
            # Пробуем разные варианты URL
            url = f"{self.base_url}/forms/{hash}/public/"
            
            
            try:
                async with session.get(url, headers=headers) as response:
                    if response.status == 200:
                        return await response.json()
            except:
                return None
            
            return None
                
        except Exception as e:
            logger.error(f"Error getting form: {e}")
            return None
    
    async def submit_form(self, hash: str, user_id: int, responses: list) -> Optional[Dict[str, Any]]:
        """
        Отправить ответы на форму
        """
        try:
            if user_id not in self.user_tokens:
                logger.error(f"User {user_id} not authenticated")
                return None
            
            session = await self.get_session()
            access_token = self.user_tokens[user_id]['access']
            
            url = f"{self.base_url}/forms/{hash}/submit/"
            
            data = {
                "tg_id": user_id,
                "responses": responses
            }
            
            headers = {
                'Authorization': f"Bearer {access_token}",
                'Content-Type': 'application/json'
            }
            
            async with session.post(url, json=data, headers=headers) as response:
                if response.status == 201:
                    return await response.json()
                
                return None
                
        except Exception as e:
            logger.error(f"Error submitting form: {e}")
            return None


# Глобальный экземпляр клиента
api_client = APIClient()