from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Cat
from app.schemas import CatCreate, CatResponse, CatUpdate
from app.services import validate_breed

router = APIRouter(prefix="/cats", tags=["cats"])


@router.post("/", response_model=CatResponse, status_code=status.HTTP_201_CREATED)
async def create_cat(cat_data: CatCreate, db: AsyncSession = Depends(get_db)):
    if not await validate_breed(cat_data.breed):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid breed: '{cat_data.breed}'. Please provide a valid cat breed.",
        )

    cat = Cat(**cat_data.model_dump())
    db.add(cat)
    await db.commit()
    await db.refresh(cat)
    return cat


@router.get("/", response_model=list[CatResponse])
async def list_cats(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cat))
    cats = result.scalars().all()
    return cats


@router.get("/{cat_id}", response_model=CatResponse)
async def get_cat(cat_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cat).where(Cat.id == cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cat with id {cat_id} not found",
        )
    return cat


@router.patch("/{cat_id}", response_model=CatResponse)
async def update_cat(
    cat_id: int, cat_data: CatUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Cat).where(Cat.id == cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cat with id {cat_id} not found",
        )

    cat.salary = cat_data.salary
    await db.commit()
    await db.refresh(cat)
    return cat


@router.delete("/{cat_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_cat(cat_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Cat).where(Cat.id == cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cat with id {cat_id} not found",
        )

    await db.delete(cat)
    await db.commit()
    return None
