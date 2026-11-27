import unittest


class PostgreSQLSchemaCompatibilityTests(unittest.TestCase):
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
