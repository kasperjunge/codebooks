"""A precise definition of text classification, with verifiers that enforce it."""

from text_classification.definition import (
    AllowedClasses,
    AllowedRelation,
    AnnotationSchema,
    Class,
    ClassType,
    DirectedRelation,
    Document,
    Entity,
    Field,
    Label,
    Span,
    UndirectedRelation,
    Unit,
    Value,
)
from text_classification.verify import verify_annotation, verify_schema

__all__ = [
    "AllowedClasses",
    "AllowedRelation",
    "AnnotationSchema",
    "Class",
    "ClassType",
    "DirectedRelation",
    "Document",
    "Entity",
    "Field",
    "Label",
    "Span",
    "UndirectedRelation",
    "Unit",
    "Value",
    "verify_annotation",
    "verify_schema",
]
