import traceback
from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.database.base import Base
from app.core.config import settings
from app.core.logger import logger
from app.core.exceptions import EntityNotFoundError, DomainValidationError

ModelType = TypeVar("ModelType", bound=Base)
CreateSchemaType = TypeVar("CreateSchemaType", bound=BaseModel)
UpdateSchemaType = TypeVar("UpdateSchemaType", bound=BaseModel)


class BaseService(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        """
        CRUD object with default methods to Create, Read, Update, Delete (CRUD).
        """
        self.model = model

    async def get(self, db: AsyncSession, id: Any) -> ModelType:
        stmt = select(self.model).filter(self.model.id == id)
        result = await db.execute(stmt)
        obj = result.scalar_one_or_none()
        if not obj:
            raise EntityNotFoundError(f"{self.model.__name__} not found.")
        return obj

    async def get_all(self, db: AsyncSession, skip: int = 0, limit: int = 100) -> List[ModelType]:
        stmt = select(self.model).offset(skip).limit(limit)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, obj_in: CreateSchemaType, commit: bool = True) -> ModelType:
        obj_in_data = obj_in.model_dump()
        try:
            db_obj = self.model(**obj_in_data)
            db.add(db_obj)
            if commit:
                await db.commit()
                await db.refresh(db_obj)
            return db_obj
        except SQLAlchemyError as e:
            if commit:
                await db.rollback()
            if settings.DEBUG_MODE:
                logger.error(f"SQLAlchemyError during create on {self.model.__name__}: {str(e)}")
                logger.error(f"Traceback:\n{traceback.format_exc()}")
                logger.error(f"Payload: {obj_in_data}")
                detail = f"{e.__class__.__name__}: {str(e)}"
            else:
                detail = "Invalid request or database error during creation."
            raise DomainValidationError(detail)

    async def update(
        self,
        db: AsyncSession,
        id: Any,
        obj_in: Union[UpdateSchemaType, Dict[str, Any]],
        commit: bool = True
    ) -> ModelType:
        db_obj = await self.get(db=db, id=id)
        
        obj_data = {
            column.name: getattr(db_obj, column.name)
            for column in db_obj.__table__.columns
        }
        
        if isinstance(obj_in, dict):
            update_data = obj_in
        else:
            update_data = obj_in.model_dump(exclude_unset=True)
            
        for field in obj_data:
            if field in update_data:
                setattr(db_obj, field, update_data[field])
                
        try:
            db.add(db_obj)
            if commit:
                await db.commit()
                await db.refresh(db_obj)
            return db_obj
        except SQLAlchemyError as e:
            if commit:
                await db.rollback()
            if settings.DEBUG_MODE:
                logger.error(f"SQLAlchemyError during update on {self.model.__name__}: {str(e)}")
                logger.error(f"Traceback:\n{traceback.format_exc()}")
                logger.error(f"Payload: {update_data}")
                detail = f"{e.__class__.__name__}: {str(e)}"
            else:
                detail = "Invalid request or database error during update."
            raise DomainValidationError(detail)

    async def delete(self, db: AsyncSession, id: Any, commit: bool = True) -> ModelType:
        obj = await self.get(db=db, id=id)
        try:
            await db.delete(obj)
            if commit:
                await db.commit()
            return obj
        except SQLAlchemyError as e:
            if commit:
                await db.rollback()
            if settings.DEBUG_MODE:
                logger.error(f"SQLAlchemyError during deletion on {self.model.__name__}: {str(e)}")
                logger.error(f"Traceback:\n{traceback.format_exc()}")
                logger.error(f"Payload: ID={id}")
                detail = f"{e.__class__.__name__}: {str(e)}"
            else:
                detail = "Invalid request or database error during deletion."
            raise DomainValidationError(detail)
