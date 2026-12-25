from typing import List, Protocol

from at_simulation_api.repository.editor.function.models.models import FunctionDB
from at_simulation_api.repository.editor.imports.models.models import ImportDB
from at_simulation_api.repository.editor.resource.models.models import (
    ResourceDB,
    ResourceTypeDB,
)
from at_simulation_api.repository.editor.template.models.models import (
    IrregularEventDB,
    OperationDB,
    RuleDB,
    TemplateUsageDB,
)
from at_simulation_api.repository.model.models.models import ModelMetaDB
from at_simulation_api.repository.model.repository import ModelRepository
from at_simulation_api.service.editor.function.service import FunctionService
from at_simulation_api.service.editor.imports.service import ImportService
from at_simulation_api.service.editor.resource.service import ResourceService
from at_simulation_api.service.editor.template.models.models import Templates
from at_simulation_api.service.editor.template.service import TemplateService
from at_simulation_api.service.model.models.models import Model


class IModelRepository(Protocol):
    def create_model(self, model: ModelMetaDB) -> int: ...

    def get_model_meta(self, model_id: int) -> ModelMetaDB: ...

    def get_models(self, user_id: int) -> List[ModelMetaDB]: ...

    def update_model(self, model: ModelMetaDB) -> int: ...

    def delete_model(self, model_id: int) -> int: ...


_: IModelRepository = ModelRepository(...)  # type: ignore[arg-type, reportArgumentType]


class IModelService(Protocol):
    def check_model_rights(self, model_id: int, user_id: int) -> None: ...

    def create_model(self, model: ModelMetaDB) -> int: ...

    def get_models(self, user_id: int) -> List[ModelMetaDB]: ...

    def get_model(self, model_id: int, user_id: int) -> Model: ...


class IResourceService(Protocol):
    def create_resource_type(self, resource_type: ResourceTypeDB) -> int: ...

    def create_resource(self, resource: ResourceDB) -> int: ...

    def get_resource_type(self, resource_type_id: int, model_id: int) -> ResourceTypeDB: ...

    def get_resource_types(self, model_id: int) -> List[ResourceTypeDB]: ...

    def get_resources(self, model_id: int) -> List[ResourceDB]: ...


_: IResourceService = ResourceService(..., ...)  # type: ignore[arg-type, reportArgumentType]


class IFunctionService(Protocol):
    def create_function(self, function: FunctionDB) -> int: ...

    def get_functions(self, model_id: int) -> List[FunctionDB]: ...


_: IFunctionService = FunctionService(..., ...)  # type: ignore[arg-type, reportArgumentType]


class ITemplateService(Protocol):
    def create_irregular_event(self, template: IrregularEventDB) -> int: ...

    def create_operation(self, template: OperationDB) -> int: ...

    def create_rule(self, template: RuleDB) -> int: ...

    def create_template_usage(self, template_usage: TemplateUsageDB) -> int: ...

    def get_irregular_event(self, template_id: int, model_id: int) -> IrregularEventDB: ...

    def get_operation(self, template_id: int, model_id: int) -> OperationDB: ...

    def get_rule(self, template_id: int, model_id: int) -> RuleDB: ...

    def get_templates(self, model_id: int) -> Templates: ...

    def get_template_usages(self, model_id: int) -> List[TemplateUsageDB]: ...


_: ITemplateService = TemplateService(..., ...)  # type: ignore[arg-type, reportArgumentType]


class IImportService(Protocol):
    def create_import(self, imp: ImportDB) -> int: ...

    def get_imports(self, model_id: int) -> List[ImportDB]: ...


_: IImportService = ImportService(...)  # type: ignore[arg-type, reportArgumentType]
