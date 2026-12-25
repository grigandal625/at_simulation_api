from enum import Enum
from typing import Dict, List, Optional

from at_simulation_api.core.errors import BadRequestError, WrapMethodsMeta
from at_simulation_api.repository.editor.function.models.models import FunctionDB
from at_simulation_api.repository.editor.imports.models.models import ImportDB
from at_simulation_api.repository.editor.resource.models.models import (
    ResourceDB,
    ResourceTypeDB,
)
from at_simulation_api.repository.editor.template.models.models import (
    RelevantResourceDB,
    TemplateMetaDB,
    TemplateUsageDB,
)
from at_simulation_api.repository.model.models.models import ModelMetaDB
from at_simulation_api.service.model.dependencies import (
    IFunctionService,
    IImportService,
    IModelService,
    IResourceService,
    ITemplateService,
)
from at_simulation_api.service.model.models.models import Model
from at_simulation_api.service.model.models.transfer import (
    ModelTransfer,
    TransferIrregularEvent,
    TransferOperation,
    TransferRule,
)
from at_simulation_api.service.model.transfer_conversions import (
    to_FunctionDB,
    to_ImportDB,
    to_IrregularEventDB,
    to_ModelTransfer,
    to_OperationDB,
    to_ResourceDB,
    to_ResourceTypeDB,
    to_RuleDB,
    to_TemplateUsageDB,
)


def _as_str(value: object) -> str:
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


def _ensure_unique(names: List[str], entity: str) -> None:
    seen = set()
    for name in names:
        if name in seen:
            raise BadRequestError(f"Duplicate {entity} name: {name}")
        seen.add(name)


class ModelTransferService(metaclass=WrapMethodsMeta):
    def __init__(
        self,
        model_service: IModelService,
        resource_service: IResourceService,
        template_service: ITemplateService,
        function_service: IFunctionService,
        import_service: IImportService,
    ) -> None:
        self._model_service = model_service
        self._resource_service = resource_service
        self._template_service = template_service
        self._function_service = function_service
        self._import_service = import_service

    def export_model(self, model_id: int, user_id: int) -> ModelTransfer:
        model = self._model_service.get_model(model_id, user_id)
        imports = self._import_service.get_imports(model_id)
        return to_ModelTransfer(model, imports)

    def import_model(self, user_id: int, data: ModelTransfer) -> int:
        self._validate_unique_names(data)
        existing_names = {model.name for model in self._model_service.get_models(user_id)}
        model_name = self._get_unique_model_name(data.name, existing_names)

        model_id = self._model_service.create_model(
            ModelMetaDB(id=0, name=model_name, user_id=user_id)
        )
        self._apply_transfer(
            model_id=model_id,
            data=data,
            existing_model=None,
            existing_imports=[],
        )
        return model_id

    def _get_unique_model_name(self, base_name: str, existing_names: set[str]) -> str:
        if base_name not in existing_names:
            return base_name

        suffix = 1
        while f"{base_name} ({suffix})" in existing_names:
            suffix += 1
        return f"{base_name} ({suffix})"

    def merge_model(self, model_id: int, user_id: int, data: ModelTransfer) -> int:
        self._validate_unique_names(data)
        existing_model = self._model_service.get_model(model_id, user_id)
        existing_imports = self._import_service.get_imports(model_id)
        self._apply_transfer(
            model_id=model_id,
            data=data,
            existing_model=existing_model,
            existing_imports=existing_imports,
        )
        return model_id

    def _validate_unique_names(self, data: ModelTransfer) -> None:
        _ensure_unique([rt.name for rt in data.resource_types], "resource type")
        for resource_type in data.resource_types:
            _ensure_unique(
                [attribute.name for attribute in resource_type.attributes],
                f"attribute in resource type '{resource_type.name}'",
            )

        _ensure_unique([resource.name for resource in data.resources], "resource")
        for resource in data.resources:
            _ensure_unique(
                [attribute.attribute for attribute in resource.attributes],
                f"attribute in resource '{resource.name}'",
            )

        _ensure_unique([function.name for function in data.functions], "function")
        for function in data.functions:
            _ensure_unique(
                [parameter.name for parameter in function.params],
                f"parameter in function '{function.name}'",
            )

        _ensure_unique([imp.name for imp in data.imports], "import")
        for imp in data.imports:
            _ensure_unique(
                [package.name for package in imp.packages],
                f"package in import '{imp.name}'",
            )
            _ensure_unique(
                [
                    package.alias
                    for package in imp.packages
                    if package.alias is not None
                ],
                f"package alias in import '{imp.name}'",
            )

        template_names = [
            template.name for template in data.irregular_events
        ] + [template.name for template in data.operations] + [
            template.name for template in data.rules
        ]
        _ensure_unique(template_names, "template")
        for template in [
            *data.irregular_events,
            *data.operations,
            *data.rules,
        ]:
            _ensure_unique(
                [
                    relevant_resource.name
                    for relevant_resource in template.relevant_resources
                ],
                f"relevant resource in template '{template.name}'",
            )

        _ensure_unique(
            [usage.name for usage in data.template_usages], "template usage"
        )
        for usage in data.template_usages:
            _ensure_unique(
                [argument.relevant_resource for argument in usage.arguments],
                f"argument in template usage '{usage.name}'",
            )

    def _apply_transfer(
        self,
        model_id: int,
        data: ModelTransfer,
        existing_model: Optional[Model],
        existing_imports: List[ImportDB],
    ) -> None:
        resource_types_by_name: Dict[str, ResourceTypeDB] = {}
        resources_by_name: Dict[str, ResourceDB] = {}
        resources_id_by_name: Dict[str, int] = {}
        templates_by_name: Dict[str, TemplateMetaDB] = {}
        relevant_resources_by_template: Dict[str, Dict[str, RelevantResourceDB]] = {}
        template_usages_by_name: Dict[str, TemplateUsageDB] = {}
        functions_by_name: Dict[str, FunctionDB] = {}
        imports_by_name: Dict[str, ImportDB] = {}

        if existing_model is not None:
            for resource_type in existing_model.resource_types:
                resource_types_by_name[resource_type.name] = resource_type
            for resource in existing_model.resources:
                resources_by_name[resource.name] = resource
                resources_id_by_name[resource.name] = resource.id
            for template in [
                *existing_model.irregular_events,
                *existing_model.operations,
                *existing_model.rules,
            ]:
                templates_by_name[template.meta.name] = template.meta
                relevant_resources_by_template[template.meta.name] = {
                    relevant_resource.name: relevant_resource
                    for relevant_resource in template.meta.rel_resources
                }
            for usage in existing_model.template_usages:
                template_usages_by_name[usage.name] = usage
            for function in existing_model.functions:
                functions_by_name[function.name] = function
            for imp in existing_imports:
                imports_by_name[imp.name] = imp

        for transfer_resource_type in data.resource_types:
            existing_type = resource_types_by_name.get(transfer_resource_type.name)
            if existing_type is not None:
                if _as_str(existing_type.type) != transfer_resource_type.type:
                    raise BadRequestError(
                        f"Resource type '{transfer_resource_type.name}' already "
                        "exists with different type"
                    )
                continue

            new_id = self._resource_service.create_resource_type(
                to_ResourceTypeDB(transfer_resource_type, model_id)
            )
            created_type = self._resource_service.get_resource_type(new_id, model_id)
            resource_types_by_name[created_type.name] = created_type

        for transfer_resource in data.resources:
            resource_type = resource_types_by_name.get(
                transfer_resource.resource_type
            )
            if resource_type is None:
                raise BadRequestError(
                    f"Resource '{transfer_resource.name}' references unknown "
                    f"resource type '{transfer_resource.resource_type}'"
                )

            rta_id_by_name = {
                attribute.name: attribute.id
                for attribute in resource_type.attributes
            }
            missing_attributes = [
                attribute.attribute
                for attribute in transfer_resource.attributes
                if attribute.attribute not in rta_id_by_name
            ]
            if missing_attributes:
                raise BadRequestError(
                    f"Resource '{transfer_resource.name}' references unknown "
                    f"attributes: {', '.join(missing_attributes)}"
                )

            existing_resource = resources_by_name.get(transfer_resource.name)
            if existing_resource is not None:
                if existing_resource.resource_type_id != resource_type.id:
                    raise BadRequestError(
                        f"Resource '{transfer_resource.name}' already exists "
                        "with different type"
                    )
                continue

            new_id = self._resource_service.create_resource(
                to_ResourceDB(
                    transfer_resource,
                    model_id,
                    resource_type.id,
                    rta_id_by_name,
                )
            )
            resources_id_by_name[transfer_resource.name] = new_id

        resource_type_id_by_name = {
            name: resource_type.id
            for name, resource_type in resource_types_by_name.items()
        }

        template_items: List[
            tuple[
                TransferIrregularEvent | TransferOperation | TransferRule,
                str,
                str,
            ]
        ] = [
            (template, "IRREGULAR_EVENT", "irregular event")
            for template in data.irregular_events
        ] + [
            (template, "OPERATION", "operation")
            for template in data.operations
        ] + [
            (template, "RULE", "rule")
            for template in data.rules
        ]

        for transfer_template, category, category_name in template_items:
            missing_resource_types = [
                relevant_resource.resource_type
                for relevant_resource in transfer_template.relevant_resources
                if relevant_resource.resource_type not in resource_type_id_by_name
            ]
            if missing_resource_types:
                raise BadRequestError(
                    f"Template '{transfer_template.name}' references unknown "
                    f"resource types: {', '.join(missing_resource_types)}"
                )

            existing_template = templates_by_name.get(transfer_template.name)
            if existing_template is not None:
                if _as_str(existing_template.type) != category:
                    raise BadRequestError(
                        f"Template '{transfer_template.name}' already exists "
                        f"as different {category_name}"
                    )
                continue

            if category == "IRREGULAR_EVENT":
                new_id = self._template_service.create_irregular_event(
                    to_IrregularEventDB(
                        transfer_template, model_id, resource_type_id_by_name
                    )
                )
                created_template = self._template_service.get_irregular_event(
                    new_id, model_id
                )
            elif category == "OPERATION":
                new_id = self._template_service.create_operation(
                    to_OperationDB(
                        transfer_template, model_id, resource_type_id_by_name
                    )
                )
                created_template = self._template_service.get_operation(
                    new_id, model_id
                )
            else:
                new_id = self._template_service.create_rule(
                    to_RuleDB(
                        transfer_template, model_id, resource_type_id_by_name
                    )
                )
                created_template = self._template_service.get_rule(
                    new_id, model_id
                )

            templates_by_name[created_template.meta.name] = created_template.meta
            relevant_resources_by_template[created_template.meta.name] = {
                relevant_resource.name: relevant_resource
                for relevant_resource in created_template.meta.rel_resources
            }

        for transfer_usage in data.template_usages:
            template_meta = templates_by_name.get(transfer_usage.template)
            if template_meta is None:
                raise BadRequestError(
                    f"Template usage '{transfer_usage.name}' references unknown "
                    f"template '{transfer_usage.template}'"
                )

            template_relevant_resources = relevant_resources_by_template.get(
                transfer_usage.template, {}
            )
            relevant_resource_id_by_name = {
                name: relevant_resource.id
                for name, relevant_resource in template_relevant_resources.items()
            }
            missing_relevant_resources = [
                argument.relevant_resource
                for argument in transfer_usage.arguments
                if argument.relevant_resource not in relevant_resource_id_by_name
            ]
            if missing_relevant_resources:
                raise BadRequestError(
                    f"Template usage '{transfer_usage.name}' references unknown "
                    "relevant resources: "
                    f"{', '.join(missing_relevant_resources)}"
                )

            missing_resources = [
                argument.resource
                for argument in transfer_usage.arguments
                if argument.resource not in resources_id_by_name
            ]
            if missing_resources:
                raise BadRequestError(
                    f"Template usage '{transfer_usage.name}' references unknown "
                    f"resources: {', '.join(missing_resources)}"
                )

            existing_usage = template_usages_by_name.get(transfer_usage.name)
            if existing_usage is not None:
                if existing_usage.template_id != template_meta.id:
                    raise BadRequestError(
                        f"Template usage '{transfer_usage.name}' already exists "
                        "for different template"
                    )
                continue

            self._template_service.create_template_usage(
                to_TemplateUsageDB(
                    transfer_usage,
                    model_id,
                    template_meta.id,
                    relevant_resource_id_by_name,
                    resources_id_by_name,
                )
            )

        for transfer_function in data.functions:
            if transfer_function.name in functions_by_name:
                continue
            self._function_service.create_function(
                to_FunctionDB(transfer_function, model_id)
            )

        for transfer_import in data.imports:
            if transfer_import.name in imports_by_name:
                continue
            self._import_service.create_import(
                to_ImportDB(transfer_import, model_id)
            )
