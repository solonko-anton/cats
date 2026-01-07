from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import Cat, Mission, Target
from app.schemas import (
    AssignCatRequest,
    MissionCreate,
    MissionWithCatResponse,
    TargetResponse,
    TargetUpdate,
)

router = APIRouter(prefix="/missions", tags=["missions"])


@router.post("/", response_model=MissionWithCatResponse, status_code=status.HTTP_201_CREATED)
async def create_mission(mission_data: MissionCreate, db: AsyncSession = Depends(get_db)):
    mission = Mission()
    db.add(mission)
    await db.flush()

    for target_data in mission_data.targets:
        target = Target(mission_id=mission.id, **target_data.model_dump())
        db.add(target)

    await db.commit()

    result = await db.execute(
        select(Mission)
        .options(selectinload(Mission.targets), selectinload(Mission.cat))
        .where(Mission.id == mission.id)
    )
    mission = result.scalar_one()
    return mission


@router.get("/", response_model=list[MissionWithCatResponse])
async def list_missions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Mission).options(selectinload(Mission.targets), selectinload(Mission.cat))
    )
    missions = result.scalars().all()
    return missions


@router.get("/{mission_id}", response_model=MissionWithCatResponse)
async def get_mission(mission_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Mission)
        .options(selectinload(Mission.targets), selectinload(Mission.cat))
        .where(Mission.id == mission_id)
    )
    mission = result.scalar_one_or_none()
    if not mission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission with id {mission_id} not found",
        )
    return mission


@router.delete("/{mission_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_mission(mission_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Mission).where(Mission.id == mission_id))
    mission = result.scalar_one_or_none()
    if not mission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission with id {mission_id} not found",
        )

    if mission.cat_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete a mission that is assigned to a cat",
        )

    await db.delete(mission)
    await db.commit()
    return None


@router.post("/{mission_id}/assign", response_model=MissionWithCatResponse)
async def assign_cat_to_mission(
    mission_id: int,
    assign_data: AssignCatRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Mission)
        .options(selectinload(Mission.targets), selectinload(Mission.cat))
        .where(Mission.id == mission_id)
    )
    mission = result.scalar_one_or_none()
    if not mission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission with id {mission_id} not found",
        )

    if mission.cat_id is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mission is already assigned to a cat",
        )

    result = await db.execute(select(Cat).where(Cat.id == assign_data.cat_id))
    cat = result.scalar_one_or_none()
    if not cat:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Cat with id {assign_data.cat_id} not found",
        )

    existing_mission = await db.execute(
        select(Mission).where(Mission.cat_id == assign_data.cat_id)
    )
    if existing_mission.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cat already has an assigned mission",
        )

    mission.cat_id = assign_data.cat_id
    await db.commit()
    await db.refresh(mission)

    result = await db.execute(
        select(Mission)
        .options(selectinload(Mission.targets), selectinload(Mission.cat))
        .where(Mission.id == mission_id)
    )
    mission = result.scalar_one()
    return mission


@router.patch("/{mission_id}/targets/{target_id}", response_model=TargetResponse)
async def update_target(
    mission_id: int,
    target_id: int,
    target_data: TargetUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Mission)
        .options(selectinload(Mission.targets))
        .where(Mission.id == mission_id)
    )
    mission = result.scalar_one_or_none()
    if not mission:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Mission with id {mission_id} not found",
        )

    result = await db.execute(
        select(Target).where(Target.id == target_id, Target.mission_id == mission_id)
    )
    target = result.scalar_one_or_none()
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target with id {target_id} not found in mission {mission_id}",
        )

    if target_data.notes is not None:
        if mission.complete:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update notes: mission is already completed",
            )
        if target.complete:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update notes: target is already completed",
            )
        target.notes = target_data.notes

    if target_data.complete is not None:
        if target_data.complete and not target.complete:
            target.complete = True
            await db.flush()

            result = await db.execute(
                select(Target).where(Target.mission_id == mission_id)
            )
            all_targets = result.scalars().all()
            if all(t.complete for t in all_targets):
                mission.complete = True

    await db.commit()
    await db.refresh(target)
    return target
