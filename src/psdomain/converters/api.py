"""
Converters of what the PSRESTful API answers in protobuf (``Accept: application/protobuf``) for Order Status,
Order Shipment Notification, Invoice, Company Data, the product details and the combined prices.

Usage:
    from psdomain.converters import api
    from psdomain.model import GetOrderStatusResponseV200

    order_status = api.from_bytes(response.content, GetOrderStatusResponseV200)

    message = api.to_proto(order_status)
    order_status = api.from_proto(message)

The messages are the ones of ``psdomain/proto/<service>/<version>.proto``. The older messages of these services
(``orderstatus/orderstatus.proto``, ``osn/osn.proto``, ``companydata/companydata.proto``) and their converters
(``converters.orderstatus.v100``...) are others: the API does not answer with them.
"""
from collections.abc import Callable
from typing import Any, NamedTuple

from google.protobuf.message import Message
from pydantic import BaseModel

from psdomain.converters.extraproduct import v1 as extra_v1, v2 as extra_v2
from psdomain.converters.mirror import mirror_from_proto, mirror_to_proto
from psdomain.model import company_data as cd, invoice
from psdomain.model.base import ErrorMessage
from psdomain.model.extra_product import CombinedPPC, ExtraProductV1, ExtraProductV2
from psdomain.model.order_status import v_1_0_0 as order_status_v100, v_2_0_0 as order_status_v200
from psdomain.model.osn import v_1_0_0 as osn_v100, v_2_0_0 as osn_v200
from psdomain.proto.companydata import v100_pb2 as cd_pb
from psdomain.proto.extraproduct import v1_pb2 as extra_v1_pb, v2_pb2 as extra_v2_pb
from psdomain.proto.invoice import v100_pb2 as invoice_pb
from psdomain.proto.orderstatus import v100_pb2 as order_status_v100_pb, v200_pb2 as order_status_v200_pb
from psdomain.proto.osn import v100_pb2 as osn_v100_pb, v200_pb2 as osn_v200_pb


class Converter(NamedTuple):
    message: type[Message]
    to_proto: Callable[[Any], Message]
    from_proto: Callable[[Any], BaseModel]


# The answers whose message has the fields of the model, one by one.
MIRRORED: dict[type[BaseModel], type[Message]] = {
    order_status_v100.OrderStatusTypesResponse: order_status_v100_pb.GetOrderStatusTypesResponse,
    order_status_v200.GetOrderStatusResponseV200: order_status_v200_pb.GetOrderStatusResponse,
    order_status_v200.GetIssueResponseV200: order_status_v200_pb.GetIssueResponse,
    order_status_v200.GetServiceMethodsResponseV200: order_status_v200_pb.GetServiceMethodsResponse,
    osn_v100.GetOrderShipmentNotificationResponse: osn_v100_pb.GetOrderShipmentNotificationResponse,
    osn_v200.GetOrderShipmentNotificationResponseV200: osn_v200_pb.GetOrderShipmentNotificationResponse,
    invoice.GetInvoiceResponse: invoice_pb.GetInvoicesResponse,
    invoice.GetVoidedResponse: invoice_pb.GetVoidedInvoicesResponse,
    cd.GetCompanyDataResponse: cd_pb.GetCompanyDataResponse,
    cd.GetContactsResponse: cd_pb.GetContactsResponse,
    cd.GetPhysicalLocationsResponse: cd_pb.GetPhysicalLocationsResponse,
    cd.GetShippingMethodsResponse: cd_pb.GetShippingMethodsResponse,
    cd.GetAvailablePromoStandardsServicesResponse: cd_pb.GetAvailablePromoStandardsServicesResponse,
    cd.GetPromoStandardsServiceDetailsResponse: cd_pb.GetPromoStandardsServiceDetailsResponse,
    cd.GetServiceMethodsResponse: cd_pb.GetServiceMethodsResponse,
    cd.GetPaymentMethodsResponse: cd_pb.GetPaymentMethodsResponse,
    cd.GetPaymentTermsResponse: cd_pb.GetPaymentTermsResponse,
    cd.GetPoliciesResponse: cd_pb.GetPoliciesResponse,
    cd.GetCertificationsResponse: cd_pb.GetCertificationsResponse,
    cd.GetBusinessCharacteristicsResponse: cd_pb.GetBusinessCharacteristicsResponse,
}


def _order_status_details_to_proto(response: order_status_v100.OrderStatusDetailsResponse):
    """errorMessage is a text or a code with a description, which the message has as two fields."""
    message = order_status_v100_pb.GetOrderStatusDetailsResponse()
    if response.OrderStatusArray is not None:
        message.order_status_array.CopyFrom(
            mirror_to_proto(response.OrderStatusArray, order_status_v100_pb.OrderStatusArray))
    if isinstance(response.errorMessage, ErrorMessage):
        message.error_message_coded.CopyFrom(
            mirror_to_proto(response.errorMessage, order_status_v100_pb.ErrorMessage))
    elif response.errorMessage is not None:
        message.error_message_text = response.errorMessage
    return message


def _order_status_details_from_proto(message) -> order_status_v100.OrderStatusDetailsResponse:
    orders = None
    if message.HasField('order_status_array'):
        orders = mirror_from_proto(message.order_status_array, order_status_v100.OrderStatusArray)
    error = message.WhichOneof('error_message')
    if error == 'error_message_coded':
        error = mirror_from_proto(message.error_message_coded, ErrorMessage)
    elif error == 'error_message_text':
        error = message.error_message_text
    return order_status_v100.OrderStatusDetailsResponse(OrderStatusArray=orders, errorMessage=error)


def _mirrored(model: type[BaseModel], message: type[Message]) -> Converter:
    return Converter(message, lambda response: mirror_to_proto(response, message, model),
                     lambda found: mirror_from_proto(found, model))


CONVERTERS: dict[type[BaseModel], Converter] = {
    **{model: _mirrored(model, message) for model, message in MIRRORED.items()},
    order_status_v100.OrderStatusDetailsResponse: Converter(
        order_status_v100_pb.GetOrderStatusDetailsResponse,
        _order_status_details_to_proto, _order_status_details_from_proto),
    ExtraProductV1: Converter(extra_v1_pb.ExtraProduct, extra_v1.to_proto, extra_v1.from_proto),
    ExtraProductV2: Converter(extra_v2_pb.ExtraProduct, extra_v2.to_proto, extra_v2.from_proto),
    CombinedPPC: Converter(extra_v2_pb.CombinedPpc, extra_v2.combined_ppc_to_proto, extra_v2.combined_ppc_from_proto),
}
_BY_MESSAGE = {converter.message: converter for converter in CONVERTERS.values()}


def _converter(model: type) -> Converter:
    for cls in model.__mro__:
        if cls in CONVERTERS:
            return CONVERTERS[cls]
    raise TypeError(f'{model.__name__} is not one of the answers that this module converts')


def to_proto(response: BaseModel) -> Message:
    """Convert an answer to its message."""
    return _converter(type(response)).to_proto(response)


def from_proto(message: Message) -> BaseModel:
    """Convert a message to its model. Each message has only one."""
    converter = _BY_MESSAGE.get(type(message))
    if converter is None:
        raise TypeError(f'{type(message).__name__} is not one of the messages that this module converts')
    return converter.from_proto(message)


def from_bytes[T: BaseModel](body: bytes, model: type[T]) -> T:
    """Read the body of a protobuf answer.

    Args:
        body: The body of an answer whose content type is protobuf. An error of the API is always JSON.
        model: The model of the route's answer, one of CONVERTERS

    Raises:
        TypeError: this module doesn't convert that model
        google.protobuf.message.DecodeError: the body is not that message
    """
    if model not in CONVERTERS:
        raise TypeError(f'{model.__name__} is not one of the answers that this module converts')
    converter = CONVERTERS[model]
    return converter.from_proto(converter.message.FromString(body))
