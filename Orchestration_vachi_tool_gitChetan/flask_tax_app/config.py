"""
Configuration settings for Flask Tax App
Customize these settings for your environment
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

class Config:
    """Base configuration"""
    
    # Flask Settings
    SECRET_KEY = os.getenv('SECRET_KEY', os.urandom(32).hex())
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'
    
    # Server Settings
    HOST = os.getenv('HOST', '0.0.0.0')
    PORT = int(os.getenv('PORT', 5000))
    THREADED = True
    
    # Upload Settings
    MAX_CONTENT_LENGTH = int(os.getenv('MAX_CONTENT_LENGTH', 1 * 1024 * 1024 * 1024))  # 1GB
    UPLOAD_FOLDER = Path(__file__).parent / 'uploads'
    ALLOWED_EXTENSIONS = {'xlsx', 'xls', 'csv'}
    
    # Output Directory (where generated files are saved)
    OUTPUT_BASE_DIR = os.getenv('OUTPUT_BASE_DIR', r'D:\Vanshita sharma\Output')
    
    # Session Settings
    SESSION_COOKIE_SECURE = os.getenv('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    PERMANENT_SESSION_LIFETIME = 3600  # 1 hour
    
    # API Keys
    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
    
    # Logging
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', 'flask_tax_app.log')
    
    # Branding
    APP_NAME = 'Tax Processing Orchestration'
    COMPANY_NAME = 'Harshwal & Company LLP'
    POWERED_BY = 'Vachi.ai'
    PRIMARY_COLOR = '#413178'  # Purple
    
    # Features
    ENABLE_FILE_CLEANUP = True  # Auto-delete old uploads
    FILE_CLEANUP_HOURS = 24     # Delete files older than 24 hours
    ENABLE_DOWNLOAD_TRACKING = False  # Track file downloads
    
    @staticmethod
    def init_app(app):
        """Initialize application with config"""
        # Create upload folder if it doesn't exist
        Config.UPLOAD_FOLDER.mkdir(exist_ok=True)
        
        # Validate API key
        if not Config.GEMINI_API_KEY:
            print("WARNING: GEMINI_API_KEY not set in environment!")


class DevelopmentConfig(Config):
    """Development configuration"""
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    """Production configuration"""
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True  # Require HTTPS
    
    @staticmethod
    def init_app(app):
        Config.init_app(app)
        
        # Production-specific initialization
        import logging
        from logging.handlers import RotatingFileHandler
        
        # Set up file logging
        if not app.debug:
            file_handler = RotatingFileHandler(
                Config.LOG_FILE,
                maxBytes=10240000,  # 10MB
                backupCount=10
            )
            file_handler.setFormatter(logging.Formatter(
                '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
            ))
            file_handler.setLevel(logging.INFO)
            app.logger.addHandler(file_handler)
            
            app.logger.setLevel(logging.INFO)
            app.logger.info('Tax App startup')


class TestingConfig(Config):
    """Testing configuration"""
    TESTING = True
    DEBUG = True
    WTF_CSRF_ENABLED = False


# Configuration dictionary
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(config_name=None):
    """Get configuration based on environment"""
    if config_name is None:
        config_name = os.getenv('FLASK_ENV', 'development')
    
    return config.get(config_name, config['default'])
