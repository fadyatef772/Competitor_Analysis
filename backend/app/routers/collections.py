"""Collections (saved inspiration library) API."""

from typing import Annotated, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from supabase import AsyncClient

from app.db.repositories.collections import CollectionsRepository
from app.dependencies.auth import CurrentUser, get_current_user, get_user_db

router = APIRouter(prefix="/api/collections", tags=["collections"])


class CreateCollectionRequest(BaseModel):
    name: str
    description: str = ""
    color: str = "#6366f1"


class AddItemRequest(BaseModel):
    item_type: str
    viral_post_id: Optional[str] = None
    hook_id: Optional[str] = None
    item_preview: Optional[dict] = None
    tags: Optional[List[str]] = None
    notes: str = ""


@router.post("", status_code=201)
async def create_collection(
    body: CreateCollectionRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    collection = await repo.create_collection(
        user_id=user.id,
        name=body.name,
        description=body.description,
        color=body.color,
    )
    return collection


@router.get("")
async def list_collections(
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    collections = await repo.list_collections(user_id=user.id)
    return {"collections": collections, "total": len(collections)}


@router.get("/{collection_id}")
async def get_collection(
    collection_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    collection = await repo.get_collection(user_id=user.id, collection_id=collection_id)
    items = await repo.list_items(user_id=user.id, collection_id=collection_id)
    return {"collection": collection, "items": items}


@router.post("/{collection_id}/items", status_code=201)
async def add_item(
    collection_id: str,
    body: AddItemRequest,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    item = await repo.add_item(
        user_id=user.id,
        collection_id=collection_id,
        item_type=body.item_type,
        viral_post_id=body.viral_post_id,
        hook_id=body.hook_id,
        item_preview=body.item_preview,
        tags=body.tags,
        notes=body.notes,
    )
    return item


@router.delete("/{collection_id}/items/{item_id}", status_code=204)
async def remove_item(
    collection_id: str,
    item_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    await repo.remove_item(user_id=user.id, item_id=item_id, collection_id=collection_id)


@router.delete("/{collection_id}", status_code=204)
async def delete_collection(
    collection_id: str,
    user: Annotated[CurrentUser, Depends(get_current_user)],
    db: Annotated[AsyncClient, Depends(get_user_db)],
):
    repo = CollectionsRepository(db)
    await repo.delete_collection(user_id=user.id, collection_id=collection_id)
