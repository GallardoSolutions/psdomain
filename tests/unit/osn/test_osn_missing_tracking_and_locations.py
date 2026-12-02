"""OSN answers with a package that has no tracking number, or a 1.0.0 sales order without shipment locations,
validate instead of rejecting the whole response.

Cutter & Buck's OSN 1.0.0 sends both: a package whose trackingNumber is null (shipped, no tracking number yet,
or freight) and a sales order whose ShipmentLocationArray is null. The schema requires them, but one such
notification used to fail the validation of every notification in the answer. All data here is made up.
"""
import pytest

from psdomain.converters.osn import v100 as osn_v100
from psdomain.model.osn.v_1_0_0 import GetOrderShipmentNotificationResponse, Package
from psdomain.model.osn.v_2_0_0 import GetOrderShipmentNotificationResponseV200
from psdomain.model.osn.v_2_0_0 import Package as PackageV200

ADDRESS = {
    'address1': '100 Example Way', 'address2': None, 'address3': None, 'address4': None,
    'city': 'Springfield', 'region': 'IL', 'postalCode': '62701', 'country': 'US',
}


def package(tracking_number):
    return {
        'id': 1, 'trackingNumber': tracking_number, 'shipmentDate': '2026-11-30T00:00:00',
        'dimUOM': None, 'length': None, 'width': None, 'height': None, 'weightUOM': None, 'weight': None,
        'carrier': 'UPS', 'shipmentMethod': 'Ground', 'shippingAccount': None, 'shipmentTerms': None,
        'ItemArray': None,
    }


def sales_order(number, locations):
    return {'salesOrderNumber': number, 'complete': True, 'ShipmentLocationArray': locations}


def locations(tracking_number):
    return {'ShipmentLocation': [{
        'id': 1, 'complete': True, 'ShipFromAddress': ADDRESS, 'ShipToAddress': ADDRESS,
        'shipmentDestinationType': None, 'PackageArray': {'Package': [package(tracking_number)]},
    }]}


def notification(po, order):
    return {'purchaseOrderNumber': po, 'complete': True, 'SalesOrderArray': {'SalesOrder': [order]}}


def response_v100():
    return {
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [
            notification('PO-1', sales_order('SO-1', locations('1Z0000000000000001'))),
            notification('PO-2', sales_order('SO-2', locations(None))),
            notification('PO-3', sales_order('SO-3', None)),
        ]},
        'ErrorMessage': None,
    }


def orders(resp):
    return [n.SalesOrderArray.SalesOrder[0] for n in resp.OrderShipmentNotificationArray.OrderShipmentNotification]


def test_v100_answer_with_a_missing_tracking_number_and_missing_locations_validates():
    complete, no_tracking, no_locations = orders(GetOrderShipmentNotificationResponse.model_validate(response_v100()))

    assert complete.ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0].trackingNumber == \
        '1Z0000000000000001'
    assert no_tracking.ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0].trackingNumber is None
    assert no_locations.ShipmentLocationArray.ShipmentLocation == []


def test_v100_missing_locations_are_an_empty_array_in_json():
    dumped = GetOrderShipmentNotificationResponse.model_validate(response_v100()).model_dump(mode='json')
    order = dumped['OrderShipmentNotificationArray']['OrderShipmentNotification'][2]['SalesOrderArray'][
        'SalesOrder'][0]
    assert order['ShipmentLocationArray'] == {'ShipmentLocation': []}


@pytest.mark.parametrize('model', [Package, PackageV200])
def test_package_without_tracking_number_has_no_tracking_url(model):
    data = package(None)
    if model is PackageV200:
        data = {'id': 1, 'trackingNumber': None, 'shipmentDate': '2026-11-30T00:00:00', 'Dimension': None,
                'FreightDetails': {'carrier': 'UPS', 'service': 'Ground'}, 'shippingAccount': None,
                'shipmentTerms': None, 'ItemArray': None, 'preProductionProof': None}
    pkg = model.model_validate(data)
    assert pkg.trackingNumber is None
    assert pkg.tracking_url is None


def test_v200_answer_with_a_missing_tracking_number_validates():
    shipment = {
        'destinationShippedInFull': True, 'customerPickup': False, 'shipmentDestinationType': None,
        'ShipFromAddress': {}, 'ShipToAddress': {},
        'PackageArray': {'Package': [{
            'id': 1, 'trackingNumber': None, 'shipmentDate': '2026-11-30T00:00:00', 'Dimension': None,
            'FreightDetails': None, 'shippingAccount': None, 'shipmentTerms': None, 'ItemArray': None,
            'preProductionProof': None,
        }]},
    }
    resp = GetOrderShipmentNotificationResponseV200.model_validate({
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [{
            'purchaseOrderNumber': 'PO-1', 'purchaseOrderShippedInFull': True,
            'SalesOrderArray': {'SalesOrder': [{
                'salesOrderNumber': 'SO-1', 'salesOrderShippedInFull': True,
                'ShipmentArray': {'Shipment': [shipment]},
            }]},
        }]},
        'ServiceMessageArray': None,
    })
    pkg = resp.OrderShipmentNotificationArray.OrderShipmentNotification[0].SalesOrderArray.SalesOrder[0] \
        .ShipmentArray.Shipment[0].PackageArray.Package[0]
    assert pkg.trackingNumber is None


def test_v100_cache_round_trip_keeps_every_notification():
    pytest.importorskip('google.protobuf')
    resp = GetOrderShipmentNotificationResponse.model_validate(response_v100())
    back = osn_v100.from_proto(osn_v100.to_proto(resp))

    complete, no_tracking, no_locations = orders(back)
    assert complete.ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0].trackingNumber == \
        '1Z0000000000000001'
    # protobuf strings have no null: the cache reads a missing tracking number back as ''
    assert not no_tracking.ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0].trackingNumber
    assert no_locations.ShipmentLocationArray.ShipmentLocation == []
