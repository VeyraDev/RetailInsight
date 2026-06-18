from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.datasets.service import DatasetService
from app.models.user import User
from app.schemas.common import success

router = APIRouter(prefix="/api/datasets", tags=["数据集"])


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    dataset_name: str | None = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = await DatasetService(db).upload(current_user.id, file, dataset_name)
    return success(result)


@router.get("")
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = DatasetService(db).list_datasets(current_user.id)
    return success(result)


@router.get("/{dataset_id}")
def get_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = DatasetService(db).get_detail(dataset_id, current_user.id)
    return success(result)


@router.get("/{dataset_id}/preview")
def preview_dataset(
    dataset_id: int,
    page: int = Query(1, ge=1),
    page_size: int | None = Query(None, ge=1, le=200),
    source: str = Query("original", pattern="^(original|processed)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = DatasetService(db).preview(dataset_id, current_user.id, page, page_size, source)
    return success(result)


@router.get("/{dataset_id}/columns")
def get_columns(
    dataset_id: int,
    source: str = Query("auto", pattern="^(auto|original|processed)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = DatasetService(db).get_columns(dataset_id, current_user.id, source)
    return success(result)


@router.delete("/{dataset_id}")
def delete_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    DatasetService(db).delete(dataset_id, current_user.id)
    return success(msg="删除成功")
