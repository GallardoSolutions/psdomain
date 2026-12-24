"""The messages the PSRESTful API answers with, to and from the models: nothing may be lost.

Every value here is made up.
"""
import json
from decimal import Decimal

import pytest
from google.protobuf.message import DecodeError
from pydantic import ValidationError

from psdomain.converters import api
from psdomain.converters.mirror import mirror_fields, mirror_from_proto, mirror_to_proto
from psdomain.model import GetIssueResponseV200, GetOrderStatusResponseV200, GetServiceMethodsResponseV200, \
    OrderStatusDetailsResponse, OrderStatusTypesResponse, ProductV200, company_data as cd
from psdomain.model.base import ErrorMessage
from psdomain.model.extra_product import CombinedPPC, DecorationCapability, NormalizedSubcategoryRef
from psdomain.model.invoice import GetInvoiceResponse, GetVoidedResponse
from psdomain.model.osn.v_1_0_0 import GetOrderShipmentNotificationResponse
from psdomain.model.osn.v_2_0_0 import GetOrderShipmentNotificationResponseV200
from psdomain.proto.extraproduct import v1_pb2, v2_pb2
from psdomain.proto.product import v200_pb2

MIRRORED = {
    **api.MIRRORED,
    CombinedPPC: v2_pb2.CombinedPpc,
    NormalizedSubcategoryRef: v2_pb2.NormalizedSubcategory,
    DecorationCapability: v1_pb2.DecorationCapability,
}


def pairs(model, message, found=None):
    """The model and the message, and all the ones inside."""
    found = {} if found is None else found
    if (model, message) not in found:
        found[model, message] = None
        for field in mirror_fields(model, message):
            if field.nested:
                nested = message.DESCRIPTOR.fields_by_name[field.proto].message_type._concrete_class
                pairs(field.nested, nested, found)
    return found


@pytest.mark.parametrize('model', MIRRORED, ids=lambda m: f'{m.__module__}.{m.__name__}')
def test_every_field_has_its_counterpart(model):
    # A field of the message without one in the model raises in mirror_fields
    for inner, message in pairs(model, MIRRORED[model]):
        assert {field.model for field in mirror_fields(inner, message)} == set(inner.model_fields), inner


def same(model, answer: dict):
    """The answer's JSON comes back from the message's bytes, to the letter."""
    response = model.model_validate_json(json.dumps(answer))
    back = api.from_bytes(api.to_proto(response).SerializeToString(), model)
    assert type(back) is model
    assert back == response
    assert back.model_dump_json() == response.model_dump_json()
    return back


SERVICE_MESSAGES = {'ServiceMessage': [{'code': 160, 'description': 'No results', 'severity': 'Information'}]}
ADDRESS = {'address1': '1 Main St', 'address2': None, 'address3': '', 'address4': None, 'city': 'Springfield',
           'region': 'IL', 'postalCode': '62701', 'country': 'US'}


def test_order_status_v100():
    detail = {'factoryOrderNumber': 'F-1', 'statusID': 60, 'statusName': 'In Production', 'responseRequired': None,
              'validTimestamp': '2026-12-01T10:20:30', 'expectedShipDate': '2026-12-05T00:00:00Z',
              'expectedDeliveryDate': None, 'additionalExplanation': '',
              'ResponseToArray': {'RespondTo': [{'name': 'Ann', 'emailAddress': None, 'phoneNumber': '555-0100'}]}}
    back = same(OrderStatusDetailsResponse, {
        'OrderStatusArray': {'OrderStatus': [{'purchaseOrderNumber': 'PO-1',
                                              'OrderStatusDetailArray': {'OrderStatusDetail': [detail]}}]},
        'errorMessage': None})
    found = back.OrderStatusArray.OrderStatus[0].OrderStatusDetailArray.OrderStatusDetail[0]
    # A date without a time zone has none in the message either
    assert found.validTimestamp.tzinfo is None
    assert found.expectedShipDate.tzinfo is not None
    assert found.additionalExplanation == ''


@pytest.mark.parametrize('error', [None, '', 'Order not found', {'code': 301, 'description': 'Not found'}])
def test_order_status_v100_error_is_a_text_or_a_code(error):
    same(OrderStatusDetailsResponse, {'OrderStatusArray': None, 'errorMessage': error})


def test_order_status_types():
    same(OrderStatusTypesResponse, {'StatusArray': {'Status': [{'id': 10, 'name': 'Order Received'}]},
                                    'errorMessage': None})


def test_order_status_v200():
    contact = {'accountName': 'Acme', 'contactType': 'Order', 'contactDetails': {'email': 'ann@example.com'}}
    detail = {
        'salesOrderNumber': 'SO-1', 'status': 'inProduction', 'expectedShipDate': '2026-12-05',
        'qualityProofURL': 'https://example.com/proof', 'validTimestamp': '2026-12-01T10:20:30-05:00',
        'OrderContactArray': {'Contact': [contact]},
        'ProductArray': {'Product': [{'productId': 'P-1', 'salesOrderLineNumber': '1',
                                      'QuantityOrdered': {'value': '1.50', 'uom': 'EA'}, 'status': 'received'}]},
        'IssueArray': {'Issue': []},
    }
    back = same(GetOrderStatusResponseV200, {
        'OrderStatusArray': {'OrderStatus': [{'purchaseOrderNumber': 'PO-1', 'auditURL': 'https://example.com/a',
                                              'OrderStatusDetailArray': {'OrderStatusDetail': [detail]}}]},
        'ServiceMessageArray': SERVICE_MESSAGES})
    product = back.OrderStatusArray.OrderStatus[0].OrderStatusDetailArray.OrderStatusDetail[0].ProductArray.Product[0]
    assert str(product.QuantityOrdered.value) == '1.50'
    assert product.QuantityShipped is None


def test_issue_and_service_methods():
    parameter = {'parameterId': '1', 'name': 'Approved', 'displayOrder': 0, 'required': False,
                 'validResponseArray': {'ValidResponseTo': [{'value': 'Yes'}]}}
    resolution = {'resolutionId': 'R', 'resolutionName': 'Approve', 'resolutionDescription': 'Approve the proof',
                  'ParameterArray': {'Parameter': [parameter]}}
    same(GetIssueResponseV200, {
        'IssueArray': {'Issue': [{'issueId': 'I-1', 'issueStatus': 'Open', 'issueCategory': 'proofHold',
                                  'urgentResponseRequired': False, 'issueResolutionURL': 'https://example.com/i',
                                  'ResolutionArray': {'Resolution': [resolution]}}]},
        'ServiceMessageArray': None})
    same(GetServiceMethodsResponseV200, {'ServiceMethodArray': {'serviceMethod': ['getIssue']}})


def test_osn_v100():
    package = {'id': 0, 'trackingNumber': '1Z', 'shipmentDate': '2026-12-05T00:00:00', 'dimUOM': 'Inches',
               'length': 0.0, 'width': 10.25, 'height': None, 'weightUOM': 'Pounds', 'weight': 3.1, 'carrier': 'UPS',
               'shipmentMethod': 'Ground', 'shipmentTerms': None,
               'ItemArray': {'Item': [{'supplierProductId': 'P', 'supplierPartId': None, 'distributorProductId': None,
                                       'distributorPartId': None, 'purchaseOrderLineNumber': 1, 'quantity': 0.0}]}}
    location = {'id': None, 'complete': True, 'ShipFromAddress': ADDRESS, 'ShipToAddress': ADDRESS,
                'shipmentDestinationType': 'Commercial', 'PackageArray': {'Package': [package]}}
    order = {'salesOrderNumber': 'SO', 'complete': False, 'ShipmentLocationArray': {'ShipmentLocation': [location]}}
    back = same(GetOrderShipmentNotificationResponse, {
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [
            {'purchaseOrderNumber': 'PO', 'complete': False, 'SalesOrderArray': {'SalesOrder': [order]}}]},
        'ErrorMessage': None})
    sales_order = back.OrderShipmentNotificationArray.OrderShipmentNotification[0].SalesOrderArray.SalesOrder[0]
    found = sales_order.ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0]
    # Zero is not "not sent"
    assert (found.length, found.height, found.ItemArray.Item[0].quantity) == (0.0, None, 0.0)


def test_osn_v200():
    package = {'id': 1, 'trackingNumber': None, 'shipmentDate': None, 'preProductionProof': 'No',
               'Dimension': {'DimensionSize': {'dimUOM': 'Inches', 'length': '10.50', 'width': None, 'height': '0'},
                             'DimensionWeight': None},
               'FreightDetails': {'carrier': 'UPS', 'service': 'Ground'}, 'shippingAccount': None,
               'shipmentTerms': None,
               'ItemArray': {'Item': [{'supplierProductId': 'P', 'supplierPartId': 'P-1', 'distributorProductId': None,
                                       'distributorPartId': None, 'purchaseOrderLineNumber': None,
                                       'Quantity': {'value': '12.00', 'uom': 'EA'}}]}}
    shipment = {'destinationShippedInFull': True, 'customerPickup': False,
                'shipFromAddress': {'attentionTo': 'Dock 4'}, 'shipToAddress': {},
                'shipmentDestinationType': None, 'PackageArray': {'Package': [package]}}
    order = {'salesOrderNumber': 'SO', 'salesOrderShippedInFull': True, 'ShipmentArray': {'Shipment': [shipment]}}
    same(GetOrderShipmentNotificationResponseV200, {
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [
            {'purchaseOrderNumber': 'PO', 'purchaseOrderShippedInFull': False,
             'SalesOrderArray': {'SalesOrder': [order]}}]},
        'ServiceMessageArray': None})


def invoice(**fields):
    line = {'invoiceLineItemNumber': '1.0000', 'productId': 'P', 'partId': None, 'purchaseOrderLineItemNumber': None,
            'orderedQuantity': '0', 'invoiceQuantity': '12.00', 'backOrderedQuantity': None, 'quantityUOM': 'EA',
            'lineItemDescription': 'Mug', 'unitPrice': '1.5000', 'discountAmount': None, 'extendedPrice': '18.00',
            'distributorProductId': None, 'distributorPartId': None}
    return {'invoiceNumber': 'I-1', 'invoiceType': 'INVOICE', 'invoiceDate': '2026-12-01',
            'paymentDueDate': '2026-12-31', 'currency': 'USD', 'salesAmount': '18.00', 'shippingAmount': '0',
            'handlingAmount': '0.00', 'taxAmount': '1.10', 'invoiceAmount': '19.10', 'advancePaymentAmount': '0',
            'invoiceAmountDue': '19.10', 'InvoiceLineItemsArray': {'InvoiceLineItem': [line]}, **fields}


def test_invoice():
    back = same(GetInvoiceResponse, {'ServiceMessageArray': None, 'InvoiceArray': {'Invoice': [
        invoice(),
        invoice(BillTo={'AccountInfo': {'accountName': 'Acme', 'address1': '1 Main St'}},
                SalesOrderNumbersArray={'SalesOrderNumber': [{'salesOrderNumber': 'SO-1'}]},
                TaxArray={'tax': [{'taxType': 'SALES', 'taxJurisdiction': 'IL', 'taxAmount': '1.10'}]}),
        invoice(SalesOrderNumbersArray={'SalesOrderNumber': []}, TaxArray={'tax': []}),
    ]}})
    first, _, empty = back.InvoiceArray.Invoice
    line = first.InvoiceLineItemsArray.InvoiceLineItem[0]
    assert (str(line.unitPrice), line.orderedQuantity, line.backOrderedQuantity) == ('1.5000', Decimal(0), None)
    # A null list is not an empty one
    assert first.TaxArray is None
    assert empty.TaxArray.tax == []


def test_voided_invoices():
    voided = {'invoiceNumber': 'I-1', 'voidDate': '2026-12-01'}
    same(GetVoidedResponse, {'VoidedInvoiceArray': {'VoidedInvoice': [voided]},
                             'ServiceMessageArray': SERVICE_MESSAGES})


@pytest.mark.filterwarnings('error::DeprecationWarning')
@pytest.mark.parametrize('model, answer', [
    (cd.GetCompanyDataResponse, {'CompanyData': {
        'name': 'Acme', 'website': 'https://example.com', 'logoUrl': None,
        'Contact': {'contactName': 'Sales', 'PhoneArray': {'Phone': [{'phoneType': 'Office',
                                                                      'phoneNumber': '555-0100'}]}},
        'IdentifierArray': {'Identifier': [{'identifierType': 'UPIC', 'identifierNumber': 'ACME'}]},
        'BusinessLineArray': {'BusinessLine': [{'businessLineId': '1', 'name': 'Mugs', 'BrandArray': {
            'Brand': [{'brandId': '1', 'brandName': 'Mugly', 'brandLogoUrl': None}]}}]}}}),
    (cd.GetContactsResponse, {'ContactArray': {'Contact': [{'contactName': 'Sales', 'email': 'a@example.com'}]}}),
    (cd.GetPhysicalLocationsResponse, {'PhysicalLocationArray': {'PhysicalLocation': [
        {'physicalLocationId': '1', 'fobId': 'F', 'Address': {
            'addressName': 'Main', 'address1': '1 Main St', 'city': 'Springfield', 'region': 'IL',
            'postalCode': '62701'}}]}}),
    (cd.GetShippingMethodsResponse, {'ShippingMethodArray': {'ShippingMethod': [
        {'shippingMethodId': '1', 'shippingMethodName': 'Ground', 'isDefaultShippingMethod': None,
         'PhysicalLocationIdArray': {'physicalLocationId': ['1', '2']}},
        {'shippingMethodId': '2', 'shippingMethodName': 'Air', 'isDefaultShippingMethod': False,
         'PhysicalLocationIdArray': {'physicalLocationId': []}}]}}),
    (cd.GetAvailablePromoStandardsServicesResponse, {'PromoStandardsServiceArray': {'PromoStandardsService': [
        {'promoStandardsServiceType': 'Invoice', 'wsVersion': '1.0.0'}]}}),
    (cd.GetPromoStandardsServiceDetailsResponse, {'PromoStandardsServiceDetailArray': {'PromoStandardsServiceDetail': [
        {'promoStandardsServiceType': 'Invoice', 'wsVersion': '1.0.0', 'endpointUrl': 'https://example.com/invoice',
         'environment': 'PROD'}]}}),
    (cd.GetServiceMethodsResponse, {'ServiceMethodArray': {'serviceMethod': ['getContacts']}}),
    (cd.GetPaymentMethodsResponse, {'PaymentMethodArray': {'PaymentMethod': [
        {'paymentMethodType': 'Credit Card', 'paymentMethodName': 'Visa', 'paymentMethodSurcharge': 2.5},
        {'paymentMethodType': 'Check', 'paymentMethodName': 'Check', 'paymentMethodSurcharge': None}]}}),
    (cd.GetPaymentTermsResponse, {'PaymentTermsArray': {'PaymentTerms': [
        {'paymentTermsName': 'Net 30', 'paymentDueDays': 30, 'paymentDiscount': 0.0}]}}),
    (cd.GetPoliciesResponse, {'PolicyArray': {'Policy': [
        {'policyCategory': 'Returns', 'policyName': 'Returns', 'policyDescription': '30 days',
         'startDate': '2026-01-01'}]}}),
    (cd.GetCertificationsResponse, {'CertificationArray': {'Certification': [
        {'certificationCategory': 'Safety', 'certificationName': 'QCA'}]}}),
    (cd.GetBusinessCharacteristicsResponse, {'BusinessCharacteristicArray': {'BusinessCharacteristic': []},
                                             'ServiceMessageArray': SERVICE_MESSAGES}),
], ids=lambda value: value.__name__ if isinstance(value, type) else '')
def test_company_data(model, answer):
    same(model, answer)


def test_company_data_covers_every_method():
    assert sum(model.__module__ == cd.__name__ for model in api.CONVERTERS) == 12


@pytest.mark.parametrize('text', ['2.50', '0', '0.00'])
def test_company_data_surcharge_is_a_text_in_the_message(text):
    # The API sends the supplier's text. The model has a float.
    message = api.MIRRORED[cd.GetPaymentMethodsResponse]()
    message.payment_method_array.payment_method.add(payment_method_surcharge=text)
    method = api.from_proto(message).PaymentMethodArray.PaymentMethod[0]
    assert method.paymentMethodSurcharge == float(text)


@pytest.mark.parametrize('model', api.MIRRORED, ids=lambda m: f'{m.__module__}.{m.__name__}')
def test_an_answer_of_nulls_is_an_empty_message(model):
    response = model.model_validate(dict.fromkeys(model.model_fields))
    assert api.to_proto(response).SerializeToString() == b''
    assert api.from_bytes(b'', model) == response


def test_null_in_a_field_the_api_always_sends_is_read_as_empty():
    response = cd.GetContactsResponse.model_validate({'ContactArray': {'Contact': [{'contactName': None}]}})
    contact = api.from_proto(api.to_proto(response)).ContactArray.Contact[0]
    assert (contact.contactName, contact.email) == ('', None)


def test_a_subclass_is_converted_as_its_model():
    class Mine(GetServiceMethodsResponseV200):
        note: str = 'mine'

    answer = Mine(ServiceMethodArray={'serviceMethod': ['getIssue']})
    back = api.from_proto(api.to_proto(answer))
    assert type(back) is GetServiceMethodsResponseV200
    assert back.ServiceMethodArray.serviceMethod == ['getIssue']


def test_what_is_not_an_answer_is_refused():
    with pytest.raises(TypeError, match='ProductV200 is not one'):
        api.from_bytes(b'', ProductV200)
    with pytest.raises(TypeError, match='ErrorMessage is not one'):
        api.to_proto(ErrorMessage(code=1, description='x'))
    with pytest.raises(TypeError, match='Product is not one'):
        api.from_proto(v200_pb2.Product())


def test_json_is_not_read_as_protobuf():
    with pytest.raises(DecodeError):
        api.from_bytes(b'{"detail": "Invalid API key"}', GetInvoiceResponse)


def test_a_message_that_breaks_the_model_is_refused():
    message = v1_pb2.DecorationCapability(slug='dtf')
    assert mirror_from_proto(message, DecorationCapability).confidence is None
    broken = v2_pb2.CombinedPpc(currency='USD')
    broken.errors.add(price_type='Wholesale', configuration_type='Blank')
    with pytest.raises(ValidationError):
        mirror_from_proto(broken, CombinedPPC)


def test_a_field_without_its_counterpart_is_an_error():
    with pytest.raises(TypeError, match='has no field for psrestful.extra.v1.DecorationCapability.slug'):
        mirror_to_proto(cd.Contact(), v1_pb2.DecorationCapability)
