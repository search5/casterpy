import pytest
from casterpy.db.database import init_db


@pytest.fixture
def tmp_db(tmp_path):
    """테스트용 임시 SQLite DB"""
    db_path = tmp_path / "test.db"
    init_db(str(db_path))
    return str(db_path)


@pytest.fixture
def api(tmp_db):
    """테스트용 Api 인스턴스 (임시 DB 사용)"""
    from casterpy.api import Api
    return Api(db_path=tmp_db)
