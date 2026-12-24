"""
Converts between a model and a message that mirrors its JSON.

In the messages of the ``promostandards.*`` packages a field has the JSON name in snake_case, a list sits in a
message of its own, decimals and dates are the JSON's text, and a null is a field that is not set. So one pair of
functions converts them all, and nothing is lost: ``1.50`` stays ``1.50`` and a null list is not an empty one.

The one exception is None in a field that the API always sends (not ``optional`` in the ``.proto``): it reads back
as the empty text, 0 or False.
"""
import types
import typing
from functools import lru_cache

from google.protobuf.message import Message
from pydantic import BaseModel


class MirrorField(typing.NamedTuple):
    proto: str
    model: str
    nested: type[BaseModel] | None  # the model of a nested message, or of each item of a list
    repeated: bool
    # None and empty can't be told apart in the message, and the model has None for "nothing"
    empty_is_none: bool
    has_presence: bool
    is_text: bool


def _name(name: str) -> str:
    """logoUrl, logo_url and LogoURL are the same field."""
    return name.replace('_', '').lower()


def _alternatives(annotation) -> list:
    """The types of a union, without the aliases and Annotated around them."""
    if isinstance(annotation, typing.TypeAliasType):
        return _alternatives(annotation.__value__)
    origin = typing.get_origin(annotation)
    if origin is typing.Annotated:
        return _alternatives(typing.get_args(annotation)[0])
    if origin in (typing.Union, types.UnionType):
        return [t for arg in typing.get_args(annotation) for t in _alternatives(arg)]
    return [annotation]


def _nested_model(annotation) -> type[BaseModel] | None:
    for t in _alternatives(annotation):
        if typing.get_origin(t) is list:
            return _nested_model(typing.get_args(t)[0])
        if isinstance(t, type) and issubclass(t, BaseModel):
            return t
    return None


@lru_cache(maxsize=None)
def mirror_fields(model: type[BaseModel], message: type[Message]) -> tuple[MirrorField, ...]:
    """The fields of the message, each with the model's field of the same name.

    Raises:
        TypeError: the message has a field that the model doesn't
    """
    names = {_name(name): name for name in model.model_fields}
    fields = []
    for field in message.DESCRIPTOR.fields:
        name = names.get(_name(field.name))
        if name is None:
            raise TypeError(f'{model.__name__} has no field for {field.full_name}')
        annotation = model.model_fields[name].annotation
        nested = _nested_model(annotation) if field.message_type else None
        if field.message_type and nested is None:
            raise TypeError(f'{model.__name__}.{name} is not a model, and {field.full_name} is a message')
        fields.append(MirrorField(
            proto=field.name,
            model=name,
            nested=nested,
            repeated=field.is_repeated,
            empty_is_none=field.is_repeated and type(None) in _alternatives(annotation),
            has_presence=field.has_presence,
            is_text=field.type == field.TYPE_STRING,
        ))
    return tuple(fields)


def _fill(message: Message, model: type[BaseModel], data: dict) -> None:
    for field in mirror_fields(model, type(message)):
        value = data.get(field.model)
        if value is None:
            continue
        if field.repeated:
            items = getattr(message, field.proto)
            if field.nested is None:
                items.extend(value)
            else:
                for item in value:
                    _fill(items.add(), field.nested, item)
        elif field.nested is not None:
            nested = getattr(message, field.proto)
            nested.SetInParent()  # an empty one is not a null one
            _fill(nested, field.nested, value)
        else:
            if field.is_text:
                value = str(value)  # a decimal that the model has as a float
            elif isinstance(value, str):
                value = int(value)  # an id that the model takes as a text too
            setattr(message, field.proto, value)


def _read(message: Message, model: type[BaseModel]) -> dict:
    data = {}
    for field in mirror_fields(model, type(message)):
        value = getattr(message, field.proto)
        if field.repeated:
            value = list(value) if field.nested is None else [_read(item, field.nested) for item in value]
            if not value and field.empty_is_none:
                value = None
        elif field.has_presence and not message.HasField(field.proto):
            value = None
        elif field.nested is not None:
            value = _read(value, field.nested)
        data[field.model] = value
    return data


def mirror_to_proto[M: Message](instance: BaseModel, message: type[M], model: type[BaseModel] | None = None) -> M:
    """Convert a model to its message.

    Args:
        instance: The model to convert
        message: The class of the message
        model: The class that mirrors the message, when ``instance`` is of a subclass of it
    """
    result = message()
    _fill(result, model or type(instance), instance.model_dump(mode='json'))
    return result


def mirror_from_proto[T: BaseModel](message: Message, model: type[T]) -> T:
    """Convert a message to its model."""
    return model.model_validate(_read(message, model))
