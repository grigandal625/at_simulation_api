from fastapi import APIRouter, Depends

from at_simulation_api.delivery.core.models.models import (
    ObjectIDResponse,
    to_ObjectIDResponse,
)
from at_simulation_api.delivery.model.dependencies import (
    IModelService,
    IModelTransferService,
    get_current_user,
)
from at_simulation_api.delivery.model.models.conversions import (
    to_ModelMetaDB,
    to_ModelMetasResponse,
)
from at_simulation_api.delivery.model.models.models import (
    ModelMetaRequest,
    ModelMetasResponse,
)
from at_simulation_api.providers.model import (
    get_model_service,
    get_model_transfer_service,
)
from at_simulation_api.service.model.models.transfer import ModelTransfer

router = APIRouter(
    prefix="/models",
    tags=["models"],
)


@router.post("", response_model=ObjectIDResponse)
async def create_model(
    body: ModelMetaRequest,
    user_id: int = Depends(get_current_user),
    model_service: IModelService = Depends(get_model_service),
) -> ObjectIDResponse:
    return to_ObjectIDResponse(
        model_service.create_model(to_ModelMetaDB(body, user_id))
    )


@router.get("", response_model=ModelMetasResponse)
async def get_models(
    user_id: int = Depends(get_current_user),
    model_service: IModelService = Depends(get_model_service),
) -> ModelMetasResponse:
    return to_ModelMetasResponse(model_service.get_models(user_id))


@router.put("/{model_id}", response_model=ObjectIDResponse)
async def update_model(
    body: ModelMetaRequest,
    user_id: int = Depends(get_current_user),
    model_service: IModelService = Depends(get_model_service),
) -> ObjectIDResponse:
    return to_ObjectIDResponse(
        model_service.update_model(to_ModelMetaDB(body, user_id))
    )


@router.delete("/{model_id}", response_model=ObjectIDResponse)
async def delete_model(
    model_id: int,
    user_id: int = Depends(get_current_user),
    model_service: IModelService = Depends(get_model_service),
) -> ObjectIDResponse:
    return to_ObjectIDResponse(model_service.delete_model(model_id, user_id))


@router.get("/{model_id}/export", response_model=ModelTransfer)
async def export_model(
    model_id: int,
    user_id: int = Depends(get_current_user),
    transfer_service: IModelTransferService = Depends(get_model_transfer_service),
) -> ModelTransfer:
    return transfer_service.export_model(model_id, user_id)


@router.post("/import", response_model=ObjectIDResponse)
async def import_model(
    body: ModelTransfer,
    user_id: int = Depends(get_current_user),
    transfer_service: IModelTransferService = Depends(get_model_transfer_service),
) -> ObjectIDResponse:
    return to_ObjectIDResponse(transfer_service.import_model(user_id, body))


@router.post("/{model_id}/import", response_model=ObjectIDResponse)
async def import_model_to_existing(
    model_id: int,
    body: ModelTransfer,
    user_id: int = Depends(get_current_user),
    transfer_service: IModelTransferService = Depends(get_model_transfer_service),
) -> ObjectIDResponse:
    return to_ObjectIDResponse(transfer_service.merge_model(model_id, user_id, body))
