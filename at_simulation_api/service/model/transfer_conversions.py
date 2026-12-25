from enum import Enum
from typing import Any, Dict, List

from at_simulation_api.repository.editor.function.models.models import (
    FunctionDB,
    FunctionParameterDB,
)
from at_simulation_api.repository.editor.imports.models.models import (
    ImportDB,
    PackageDB,
)
from at_simulation_api.repository.editor.resource.models.models import (
    ResourceAttributeDB,
    ResourceDB,
    ResourceTypeAttributeDB,
    ResourceTypeDB,
)
from at_simulation_api.repository.editor.template.models.models import (
    IrregularEventBodyDB,
    IrregularEventDB,
    IrregularEventGeneratorDB,
    OperationBodyDB,
    OperationDB,
    RelevantResourceDB,
    RuleBodyDB,
    RuleDB,
    TemplateMetaDB,
    TemplateUsageArgumentDB,
    TemplateUsageDB,
    TemplateTypeEnum,
)
from at_simulation_api.service.model.models.models import Model
from at_simulation_api.service.model.models.transfer import (
    ModelTransfer,
    TransferFunction,
    TransferImport,
    TransferIrregularEvent,
    TransferOperation,
    TransferRelevantResource,
    TransferResource,
    TransferResourceType,
    TransferRule,
    TransferTemplateUsage,
)


def _enum_value(value: Any) -> str:
    if isinstance(value, Enum):
        return str(value.value)
    return str(value)


def to_ModelTransfer(model: Model, imports: List[ImportDB]) -> ModelTransfer:
    resource_type_name_by_id = {
        resource_type.id: resource_type.name
        for resource_type in model.resource_types
    }
    rta_name_by_id = {
        attribute.id: attribute.name
        for resource_type in model.resource_types
        for attribute in resource_type.attributes
    }
    resource_name_by_id = {
        resource.id: resource.name for resource in model.resources
    }

    templates = [
        *model.irregular_events,
        *model.operations,
        *model.rules,
    ]
    template_name_by_id = {
        template.meta.id: template.meta.name for template in templates
    }
    relevant_resource_name_by_id = {
        relevant_resource.id: relevant_resource.name
        for template in templates
        for relevant_resource in template.meta.rel_resources
    }

    def _to_relevant_resources(
        relevant_resources,
    ) -> List[TransferRelevantResource]:
        return [
            TransferRelevantResource(
                name=relevant_resource.name,
                resource_type=resource_type_name_by_id[
                    relevant_resource.resource_type_id
                ],
            )
            for relevant_resource in relevant_resources
        ]

    return ModelTransfer(
        name=model.meta.name,
        resource_types=[
            TransferResourceType(
                name=resource_type.name,
                type=_enum_value(resource_type.type),
                attributes=[
                    {
                        "name": attribute.name,
                        "type": _enum_value(attribute.type),
                        "default_value": attribute.default_value,
                        "enum_values_set": attribute.enum_values_set,
                    }
                    for attribute in resource_type.attributes
                ],
            )
            for resource_type in model.resource_types
        ],
        resources=[
            TransferResource(
                name=resource.name,
                to_be_traced=resource.to_be_traced,
                resource_type=resource_type_name_by_id[resource.resource_type_id],
                attributes=[
                    {
                        "attribute": rta_name_by_id[attribute.rta_id],
                        "value": attribute.value,
                    }
                    for attribute in resource.attributes
                ],
            )
            for resource in model.resources
        ],
        irregular_events=[
            TransferIrregularEvent(
                name=template.meta.name,
                relevant_resources=_to_relevant_resources(
                    template.meta.rel_resources
                ),
                generator={
                    "type": _enum_value(template.generator.type),
                    "value": template.generator.value,
                    "dispersion": template.generator.dispersion,
                },
                body=template.body.body,
            )
            for template in model.irregular_events
        ],
        operations=[
            TransferOperation(
                name=template.meta.name,
                relevant_resources=_to_relevant_resources(
                    template.meta.rel_resources
                ),
                condition=template.body.condition,
                body_before=template.body.body_before,
                delay=template.body.delay,
                body_after=template.body.body_after,
            )
            for template in model.operations
        ],
        rules=[
            TransferRule(
                name=template.meta.name,
                relevant_resources=_to_relevant_resources(
                    template.meta.rel_resources
                ),
                condition=template.body.condition,
                body=template.body.body,
            )
            for template in model.rules
        ],
        template_usages=[
            TransferTemplateUsage(
                name=usage.name,
                template=template_name_by_id[usage.template_id],
                arguments=[
                    {
                        "relevant_resource": relevant_resource_name_by_id[
                            argument.relevant_resource_id
                        ],
                        "resource": resource_name_by_id[argument.resource_id],
                    }
                    for argument in usage.arguments
                ],
            )
            for usage in model.template_usages
        ],
        functions=[
            TransferFunction(
                name=function.name,
                ret_type=function.ret_type,
                body=function.body,
                params=[
                    {"name": parameter.name, "type": parameter.type}
                    for parameter in function.params
                ],
            )
            for function in model.functions
        ],
        imports=[
            TransferImport(
                name=imp.name,
                version=imp.version,
                packages=[
                    {"name": package.name, "alias": package.alias}
                    for package in imp.packages
                ],
            )
            for imp in imports
        ],
    )


def to_ResourceTypeDB(
    transfer: TransferResourceType,
    model_id: int,
) -> ResourceTypeDB:
    return ResourceTypeDB(
        id=0,
        name=transfer.name,
        type=transfer.type,
        model_id=model_id,
        attributes=[
            ResourceTypeAttributeDB(
                id=0,
                name=attribute.name,
                type=attribute.type,
                default_value=attribute.default_value,
                enum_values_set=attribute.enum_values_set,
                resource_type_id=0,
            )
            for attribute in transfer.attributes
        ],
    )


def to_ResourceDB(
    transfer: TransferResource,
    model_id: int,
    resource_type_id: int,
    rta_id_by_name: Dict[str, int],
) -> ResourceDB:
    return ResourceDB(
        id=0,
        name=transfer.name,
        to_be_traced=transfer.to_be_traced,
        attributes=[
            ResourceAttributeDB(
                id=0,
                rta_id=rta_id_by_name[attribute.attribute],
                value=attribute.value,
                resource_id=0,
            )
            for attribute in transfer.attributes
        ],
        model_id=model_id,
        resource_type_id=resource_type_id,
    )


def _to_template_meta(
    name: str,
    template_type: TemplateTypeEnum,
    relevant_resources: List[TransferRelevantResource],
    model_id: int,
    resource_type_id_by_name: Dict[str, int],
) -> TemplateMetaDB:
    return TemplateMetaDB(
        id=0,
        name=name,
        type=template_type,
        rel_resources=[
            RelevantResourceDB(
                id=0,
                name=relevant_resource.name,
                template_id=0,
                resource_type_id=resource_type_id_by_name[
                    relevant_resource.resource_type
                ],
            )
            for relevant_resource in relevant_resources
        ],
        model_id=model_id,
    )


def to_IrregularEventDB(
    transfer: TransferIrregularEvent,
    model_id: int,
    resource_type_id_by_name: Dict[str, int],
) -> IrregularEventDB:
    return IrregularEventDB(
        meta=_to_template_meta(
            transfer.name,
            TemplateTypeEnum.IRREGULAR_EVENT,
            transfer.relevant_resources,
            model_id,
            resource_type_id_by_name,
        ),
        generator=IrregularEventGeneratorDB(
            type=transfer.generator.type,
            value=transfer.generator.value,
            dispersion=transfer.generator.dispersion,
            template_id=0,
        ),
        body=IrregularEventBodyDB(
            body=transfer.body,
            template_id=0,
        ),
    )


def to_OperationDB(
    transfer: TransferOperation,
    model_id: int,
    resource_type_id_by_name: Dict[str, int],
) -> OperationDB:
    return OperationDB(
        meta=_to_template_meta(
            transfer.name,
            TemplateTypeEnum.OPERATION,
            transfer.relevant_resources,
            model_id,
            resource_type_id_by_name,
        ),
        body=OperationBodyDB(
            condition=transfer.condition,
            body_before=transfer.body_before,
            delay=transfer.delay,
            body_after=transfer.body_after,
            template_id=0,
        ),
    )


def to_RuleDB(
    transfer: TransferRule,
    model_id: int,
    resource_type_id_by_name: Dict[str, int],
) -> RuleDB:
    return RuleDB(
        meta=_to_template_meta(
            transfer.name,
            TemplateTypeEnum.RULE,
            transfer.relevant_resources,
            model_id,
            resource_type_id_by_name,
        ),
        body=RuleBodyDB(
            condition=transfer.condition,
            body=transfer.body,
            template_id=0,
        ),
    )


def to_TemplateUsageDB(
    transfer: TransferTemplateUsage,
    model_id: int,
    template_id: int,
    relevant_resource_id_by_name: Dict[str, int],
    resource_id_by_name: Dict[str, int],
) -> TemplateUsageDB:
    return TemplateUsageDB(
        id=0,
        name=transfer.name,
        template_id=template_id,
        arguments=[
            TemplateUsageArgumentDB(
                id=0,
                relevant_resource_id=relevant_resource_id_by_name[
                    argument.relevant_resource
                ],
                template_usage_id=0,
                resource_id=resource_id_by_name[argument.resource],
            )
            for argument in transfer.arguments
        ],
        model_id=model_id,
    )


def to_FunctionDB(
    transfer: TransferFunction,
    model_id: int,
) -> FunctionDB:
    return FunctionDB(
        id=0,
        name=transfer.name,
        ret_type=transfer.ret_type,
        body=transfer.body,
        model_id=model_id,
        params=[
            FunctionParameterDB(
                id=0,
                name=parameter.name,
                type=parameter.type,
                function_id=0,
            )
            for parameter in transfer.params
        ],
    )


def to_ImportDB(
    transfer: TransferImport,
    model_id: int,
) -> ImportDB:
    return ImportDB(
        id=0,
        name=transfer.name,
        version=transfer.version,
        model_id=model_id,
        packages=[
            PackageDB(
                id=0,
                name=package.name,
                alias=package.alias,
                import_id=0,
            )
            for package in transfer.packages
        ],
    )
