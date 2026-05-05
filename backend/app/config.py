"""
Application configuration
"""
import os

class Config:
    """Application configuration"""

    @staticmethod
    def _parse_bool(value, default: bool = False) -> bool:
        """Parse common environment boolean values."""
        if value is None:
            return default
        return str(value).strip().lower() in {"1", "true", "yes", "on"}

    @staticmethod
    def _parse_int(value, default: int) -> int:
        """Parse integer environment values with a safe fallback."""
        try:
            return int(value)
        except (TypeError, ValueError):
            return default
    
    def __init__(self):
        """Initialize configuration from environment variables"""
        # MongoDB
        self.MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27018/')
        
        # Storage
        self.STORAGE_PATH = os.getenv('STORAGE_PATH', './storage')
        
        # Model settings
        self.BASE_MODEL_NAME = os.getenv('BASE_MODEL_NAME', 'Qwen/Qwen2.5-1.5B-Instruct')
        self.ADAPTER_PATH = os.getenv('ADAPTER_PATH', None)  # Path to fine-tuned adapter (local or HuggingFace repo)
        self.HUGGINGFACE_TOKEN = os.getenv('HUGGINGFACE_TOKEN', None)  # Token for private models
        self.USE_HUGGINGFACE_REPO = self._parse_bool(os.getenv('USE_HUGGINGFACE_REPO'), False)  # If adapter_path is HuggingFace repo

        # Model backend selection
        model_backend_raw = os.getenv('MODEL_BACKEND')
        mock_model = self._parse_bool(os.getenv('MOCK_MODEL'), False)
        if model_backend_raw:
            self.MODEL_BACKEND = model_backend_raw.strip().lower()
        elif mock_model:
            self.MODEL_BACKEND = 'mock'
        else:
            self.MODEL_BACKEND = 'local'

        if self.MODEL_BACKEND not in {'local', 'remote', 'mock'}:
            self.MODEL_BACKEND = 'local'

        self.MODEL_API_URL = os.getenv('MODEL_API_URL', '')
        self.MODEL_API_TOKEN = os.getenv('MODEL_API_TOKEN', '')
        self.MODEL_API_FORMAT = os.getenv('MODEL_API_FORMAT', 'openai').strip().lower()
        if self.MODEL_API_FORMAT not in {'openai', 'huggingface', 'runpod'}:
            self.MODEL_API_FORMAT = 'openai'
        self.MODEL_API_MODEL = os.getenv('MODEL_API_MODEL', '')
        self.MODEL_TIMEOUT_SECONDS = self._parse_int(os.getenv('MODEL_TIMEOUT_SECONDS'), 120)
        if self.MODEL_TIMEOUT_SECONDS <= 0:
            self.MODEL_TIMEOUT_SECONDS = 120
        self.ALLOW_CPU_MODEL = self._parse_bool(os.getenv('ALLOW_CPU_MODEL'), False)
        self.MOCK_MODEL = mock_model
        
        # RAG settings
        self.EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'BAAI/bge-small-en-v1.5')
        self.CHUNK_SIZE = self._parse_int(os.getenv('CHUNK_SIZE'), 512)
        self.CHUNK_OVERLAP = self._parse_int(os.getenv('CHUNK_OVERLAP'), 50)
        self.TOP_K_CHUNKS = self._parse_int(os.getenv('TOP_K_CHUNKS'), 5)
        self.RAG_DEBUG = self._parse_bool(os.getenv('RAG_DEBUG'), False)
        
        # Flowchart settings
        self.FLOWCHART_RENDERER = os.getenv('FLOWCHART_RENDERER', 'mermaid')  # 'mermaid' or 'graphviz'

