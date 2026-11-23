import importlib
import os
import unittest
from unittest.mock import patch

import app.config
from sqlalchemy.engine import make_url


class DatabaseConfigTests(unittest.TestCase):
    def test_postgres_connection_uses_components_and_escapes_password(self):
        variables = {
            'POSTGRES_HOST': 'db.example.test',
            'POSTGRES_PORT': '5433',
            'POSTGRES_USER': 'restaurant',
            'POSTGRES_PASSWORD': 'p@ss:/word',
            'POSTGRES_DB': 'orders',
        }
        with patch.dict(os.environ, variables):
            config = importlib.reload(app.config).Config

        uri = config.SQLALCHEMY_DATABASE_URI
        self.assertEqual(uri.drivername, 'postgresql+psycopg')
        self.assertEqual(uri.host, 'db.example.test')
        self.assertEqual(uri.port, 5433)
        self.assertEqual(uri.username, 'restaurant')
        self.assertEqual(uri.password, 'p@ss:/word')
        self.assertEqual(uri.database, 'orders')

    def test_database_url_takes_precedence(self):
        with patch.dict(os.environ, {
            'DATABASE_URL': 'postgresql://user:pass@db.test:5434/app',
            'POSTGRES_USER': 'ignored'
        }):
            config = importlib.reload(app.config).Config

        uri = make_url(config.SQLALCHEMY_DATABASE_URI)
        self.assertEqual(uri.drivername, 'postgresql+psycopg')
        self.assertEqual(uri.username, 'user')
        self.assertEqual(uri.password, 'pass')
        self.assertEqual(uri.host, 'db.test')
        self.assertEqual(uri.port, 5434)
        self.assertEqual(uri.database, 'app')

    def test_database_url_rejects_non_postgres_drivers(self):
        with patch.dict(os.environ, {'DATABASE_URL': 'mysql://user:pass@db.test/app'}):
            with self.assertRaisesRegex(ValueError, 'must use PostgreSQL'):
                importlib.reload(app.config)

        importlib.reload(app.config)

    def test_models_compile_with_postgres_constraints(self):
        from sqlalchemy.dialects import postgresql
        from sqlalchemy.schema import CreateTable

        from app import create_app
        from app.extensions import db
        import app.models

        app = create_app({
            'SQLALCHEMY_DATABASE_URI': 'sqlite://',
            'WTF_CSRF_ENABLED': False
        })
        with app.app_context():
            statements = [
                str(CreateTable(table).compile(dialect=postgresql.dialect()))
                for table in db.metadata.sorted_tables
            ]

        sql = '\n'.join(statements)
        self.assertIn('CHECK (estado IN', sql)
        self.assertNotIn('CREATE TYPE', sql)
        self.assertNotIn('AUTO_INCREMENT', sql)


if __name__ == '__main__':
    unittest.main()
