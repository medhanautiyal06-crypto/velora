import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-campus-key'
    DATABASE = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'database', 'app.db')
    UPLOAD_FOLDER = os.path.join(os.path.abspath(os.path.dirname(__file__)), 'uploads')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max upload size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
