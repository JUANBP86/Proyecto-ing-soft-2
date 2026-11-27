import os
from dotenv import load_dotenv
from sqlalchemy import URL, make_url

load_dotenv()

DATABASE_URL = os.getenv('DATABASE_URL')
if DATABASE_URL:
    DATABASE_URL = make_url(DATABASE_URL)
    if DATABASE_URL.drivername in {'postgres', 'postgresql'}:
        DATABASE_URL = DATABASE_URL.set(drivername='postgresql+psycopg')
    elif DATABASE_URL.drivername != 'postgresql+psycopg':
        raise ValueError('DATABASE_URL must use PostgreSQL with the Psycopg driver.')


class Config:
    SECRET_KEY = os.getenv('SECRET_KEY', 'clave-local-solo-desarrollo-cambiar')
    RATELIMIT_STORAGE_URI = os.getenv('RATELIMIT_STORAGE_URI', 'memory://')
    RATELIMIT_ENABLED = True

    SQLALCHEMY_DATABASE_URI = DATABASE_URL or URL.create(
        drivername='postgresql+psycopg',
        username=os.getenv('POSTGRES_USER', 'postgres'),
        password=os.getenv('POSTGRES_PASSWORD', ''),
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=int(os.getenv('POSTGRES_PORT', 5432)),
        database=os.getenv('POSTGRES_DB', 'polirestaurante'),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
