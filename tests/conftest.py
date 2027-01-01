from collections.abc import Iterator

import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from energy.config import settings
from energy.db import models  # noqa: F401  (registriert die Tabellen)
from energy.db.base import Base
from energy.db.models import Meter, MeterKind
from energy.schemas.meter import MeterCreate
from energy.services.meters import create_meter

TEST_DB = "energy_test"


@pytest.fixture(scope="session")
def engine() -> Iterator[Engine]:
    url = make_url(settings.database_url.get_secret_value()).set(database=TEST_DB)
    engine = create_engine(url)
    assert engine.url.database == TEST_DB  # Sicherheitsnetz: nie die echte DB löschen
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS btree_gist"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(engine: Engine) -> Iterator[Session]:
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(connection, join_transaction_mode="create_savepoint")
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture
def meter(session: Session) -> Meter:
    return create_meter(
        session,
        MeterCreate(name="Strom Haus", kind=MeterKind.ELECTRICITY, unit="kWh"),
    )
