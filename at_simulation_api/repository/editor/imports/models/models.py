from typing import List, Optional

from pydantic import BaseModel


class PackageDB(BaseModel):
    id: int
    name: str
    alias: Optional[str] = None
    import_id: int


class ImportDB(BaseModel):
    id: int
    name: str
    version: Optional[str] = None
    model_id: int
    packages: List[PackageDB]
