"""Aplica as migrações do Alembic.

Bases de dados antigas (criadas com create_all + scripts migrate_*.py) não têm a
tabela alembic_version. Nesse caso completa-se o esquema (tabelas, colunas e
índices que faltem) e marca-se como estando na migração inicial; a partir daí
segue o fluxo normal do `alembic upgrade head`.

Uso: python db_migrate.py
"""
import logging
import os

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, text

from database import Base, engine
from logging_setup import setup_logging
import models  # noqa: F401

logger = logging.getLogger("db_migrate")

BASELINE_REVISION = "0001"
HERE = os.path.dirname(os.path.abspath(__file__))


def _alembic_config() -> Config:
    return Config(os.path.join(HERE, "alembic.ini"))


def _complete_legacy_schema() -> None:
    """Cria o que faltar numa BD antiga para ficar igual à migração inicial."""
    Base.metadata.create_all(bind=engine)  # só cria tabelas em falta
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for column in table.columns:
                if column.name in existing:
                    continue
                col_type = column.type.compile(dialect=engine.dialect)
                logger.info("A adicionar coluna em falta %s.%s (%s)", table.name, column.name, col_type)
                conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {col_type}'))
            for index in table.indexes:
                cols = ", ".join(f'"{c.name}"' for c in index.columns)
                unique = "UNIQUE " if index.unique else ""
                conn.execute(text(f'CREATE {unique}INDEX IF NOT EXISTS "{index.name}" ON "{table.name}" ({cols})'))


def main() -> None:
    setup_logging()
    cfg = _alembic_config()
    tables = set(inspect(engine).get_table_names())

    if "alembic_version" not in tables and "users" in tables:
        logger.info("BD antiga sem Alembic detetada — a completar esquema e marcar como %s", BASELINE_REVISION)
        _complete_legacy_schema()
        command.stamp(cfg, BASELINE_REVISION)

    command.upgrade(cfg, "head")
    logger.info("Migrações aplicadas.")


if __name__ == "__main__":
    main()
