
from fastapi import APIRouter, status, Depends, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.v1.tags.repository import TagRepository
from app.api.v1.tags.schemas import TagPublic, TagCreate, TagUpdate
from app.core.db import get_db
from app.core.security import require_editor, require_admin, require_user
from app.models import User

router = APIRouter(prefix="/tags", tags=["tags"])

@router.get("", response_model=dict)
def list_tags(
        page: int = Query(1, ge=1),
        per_page: int = Query(10, ge=1, le=100),
        order_by: str = Query("id", pattern="^(id|name)$"),
        direction: str = Query("asc", pattern="^(asc|desc)$"),
        search: str | None = Query(None),
        db: Session = Depends(get_db),
):
    repository = TagRepository(db)
    return repository.list_tags(page=page, per_page=per_page, order_by=order_by, direction=direction, search=search)

@router.post("", response_model=TagPublic, response_description="Tag creado", status_code=status.HTTP_201_CREATED)
def create_tag(tag: TagCreate, db: Session = Depends(get_db), _editor: User = Depends(require_editor)) :
    repository = TagRepository(db)
    try:
        tag_created = repository.create_tag(name=tag.name)
        db.commit()
        db.refresh(tag_created)
        return tag_created
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error al crear el tag")

@router.put("/{tag-id", response_model=TagPublic)
def update_tag(
        tag_id: int,
        payload: TagUpdate,
        db: Session = Depends(get_db),
        _editor: User = Depends(require_editor),
):
    repository = TagRepository(db)
    post_updated = repository.update(tag_id, payload.name)
    if not post_updated:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag no encontrado")

    db.commit()
    return TagPublic.model_validate(post_updated)

@router.delete("/{tag-id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(
        tag_id: int,
        db: Session = Depends(get_db),
        _admin: User = Depends(require_admin),
):
    repository = TagRepository(db)
    deleted = repository.delete(tag_id)

    if not deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tag no encontrado")

    db.commit()
    return

@router.get("/popular/top")
def get_most_popular_tag(
        db: Session = Depends(get_db),
        _user: User = Depends(require_user),
):
    repository = TagRepository(db)
    row = repository.most_popular()

    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No hay tags en uso")

    return row