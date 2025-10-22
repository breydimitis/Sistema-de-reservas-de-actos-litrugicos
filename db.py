import psycopg2
from psycopg2.extras import RealDictCursor

# Configuración de la conexión
DB_CONFIG = {
    "dbname": "bdsral1",  # Cambia por el nombre real de tu BD
    "user": "postgres",        # Usuario de tu PostgreSQL
    "password": "123456", # Contraseña
    "host": "localhost",
    "port": 5432
}

def get_connection():
    try:
        conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
        return conn
    except Exception as e:
        print(f"Error conectando a la base de datos: {e}")
        return None
