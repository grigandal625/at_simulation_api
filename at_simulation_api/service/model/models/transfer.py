from typing import List, Literal, Optional, Union

from pydantic import BaseModel, Field


class TransferResourceTypeAttribute(BaseModel):
    name: str
    type: Literal["INT", "FLOAT", "BOOL", "ENUM"]
    default_value: Optional[Union[int, float, bool, str]] = None
    enum_values_set: Optional[List[str]] = None


class TransferResourceType(BaseModel):
    name: str
    type: Literal["CONSTANT", "TEMPORAL"]
    attributes: List[TransferResourceTypeAttribute] = Field(default_factory=list)


class TransferResourceAttribute(BaseModel):
    attribute: str
    value: Optional[Union[int, float, bool, str]] = None


class TransferResource(BaseModel):
    name: str
    to_be_traced: bool
    resource_type: str
    attributes: List[TransferResourceAttribute] = Field(default_factory=list)


class TransferRelevantResource(BaseModel):
    name: str
    resource_type: str


class TransferGenerator(BaseModel):
    type: Literal[
        "NORMAL", "PRECISE", "UNIFORM", "EXPONENTIAL", "GAUSSIAN", "POISSON"
    ]
    value: float
    dispersion: float


class TransferIrregularEvent(BaseModel):
    name: str
    relevant_resources: List[TransferRelevantResource] = Field(default_factory=list)
    generator: TransferGenerator
    body: str


class TransferOperation(BaseModel):
    name: str
    relevant_resources: List[TransferRelevantResource] = Field(default_factory=list)
    condition: str
    body_before: str
    delay: int
    body_after: str


class TransferRule(BaseModel):
    name: str
    relevant_resources: List[TransferRelevantResource] = Field(default_factory=list)
    condition: str
    body: str


class TransferTemplateUsageArgument(BaseModel):
    relevant_resource: str
    resource: str


class TransferTemplateUsage(BaseModel):
    name: str
    template: str
    arguments: List[TransferTemplateUsageArgument] = Field(default_factory=list)


class TransferFunctionParameter(BaseModel):
    name: str
    type: str


class TransferFunction(BaseModel):
    name: str
    ret_type: str
    body: str
    params: List[TransferFunctionParameter] = Field(default_factory=list)


class TransferPackage(BaseModel):
    name: str
    alias: Optional[str] = None


class TransferImport(BaseModel):
    name: str
    version: Optional[str] = None
    packages: List[TransferPackage] = Field(default_factory=list)


class ModelTransfer(BaseModel):
    name: str
    resource_types: List[TransferResourceType] = Field(default_factory=list)
    resources: List[TransferResource] = Field(default_factory=list)
    irregular_events: List[TransferIrregularEvent] = Field(default_factory=list)
    operations: List[TransferOperation] = Field(default_factory=list)
    rules: List[TransferRule] = Field(default_factory=list)
    template_usages: List[TransferTemplateUsage] = Field(default_factory=list)
    functions: List[TransferFunction] = Field(default_factory=list)
    imports: List[TransferImport] = Field(default_factory=list)
