import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.exports.report import ReportBuilder
from app.models.dataset import Dataset
from app.models.user import User
from app.quality.scorer import compute_quality_report


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    user = User(username="t", email="t@t.com", password_hash="x")
    session.add(user)
    session.flush()
    ds = Dataset(
        user_id=user.id,
        dataset_name="test",
        file_name="test.csv",
        file_type="csv",
        file_path="",
        row_count=3,
        column_count=2,
        missing_count=0,
        duplicate_count=0,
        quality_score=0.0,
    )
    session.add(ds)
    session.commit()
    yield session
    session.close()


def test_quality_report_has_iforest_field():
    df = pd.DataFrame({"a": [1, 2, 3, 100], "b": ["x", "y", "z", "w"]})
    report = compute_quality_report(df)
    assert "outlier_iforest" in report["column_issues"][0]


def test_report_builder_missing_dataset(db_session):
    builder = ReportBuilder(db_session)
    with pytest.raises(ValueError):
        builder.build_context(999, 1)
