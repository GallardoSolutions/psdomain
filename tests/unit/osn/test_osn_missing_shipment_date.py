"""OSN answers with a package that has no shipmentDate validate instead of rejecting the whole response.

OTTO Cap's OSN 1.0.0 answers a Ship Date search with notifications whose first package has
`"shipmentDate": null`. The schema requires it, but one such package used to fail the validation of every
notification in the answer. A shipmentDate that is there but is not a date still fails. All data here is made up.
"""
import pytest
from pydantic import ValidationError

from psdomain.converters.osn import v100 as osn_v100
from psdomain.model.osn.v_1_0_0 import GetOrderShipmentNotificationResponse, Package
from psdomain.model.osn.v_2_0_0 import GetOrderShipmentNotificationResponseV200
from psdomain.model.osn.v_2_0_0 import Package as PackageV200

ADDRESS = {
    'address1': '100 Example Way', 'address2': None, 'address3': None, 'address4': None,
    'city': 'Springfield', 'region': 'IL', 'postalCode': '62701', 'country': 'US',
}


def package_v100(shipment_date):
    return {
        'id': 1, 'trackingNumber': '1Z0000000000000001', 'shipmentDate': shipment_date,
        'dimUOM': None, 'length': None, 'width': None, 'height': None, 'weightUOM': None, 'weight': None,
        'carrier': 'UPS', 'shipmentMethod': 'Ground', 'shippingAccount': None, 'shipmentTerms': None,
        'ItemArray': None,
    }


def package_v200(shipment_date):
    return {
        'id': 1, 'trackingNumber': '1Z0000000000000001', 'shipmentDate': shipment_date, 'Dimension': None,
        'FreightDetails': {'carrier': 'UPS', 'service': 'Ground'}, 'shippingAccount': None,
        'shipmentTerms': None, 'ItemArray': None, 'preProductionProof': None,
    }


def notification_v100(po, shipment_date):
    return {
        'purchaseOrderNumber': po, 'complete': True,
        'SalesOrderArray': {'SalesOrder': [{
            'salesOrderNumber': f'SO-{po}', 'complete': True,
            'ShipmentLocationArray': {'ShipmentLocation': [{
                'id': 1, 'complete': True, 'ShipFromAddress': ADDRESS, 'ShipToAddress': ADDRESS,
                'shipmentDestinationType': None, 'PackageArray': {'Package': [package_v100(shipment_date)]},
            }]},
        }]},
    }


def response_v100():
    # OTTO Cap's shape: several notifications, each with a package without shipmentDate, and one with a date.
    return {
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [
            notification_v100('PO-1', '2026-11-30T00:00:00'),
            notification_v100('PO-2', None),
            notification_v100('PO-3', None),
        ]},
        'ErrorMessage': None,
    }


def response_v200(shipment_date):
    return {
        'OrderShipmentNotificationArray': {'OrderShipmentNotification': [{
            'purchaseOrderNumber': 'PO-1', 'purchaseOrderShippedInFull': True,
            'SalesOrderArray': {'SalesOrder': [{
                'salesOrderNumber': 'SO-1', 'salesOrderShippedInFull': True,
                'ShipmentArray': {'Shipment': [{
                    'destinationShippedInFull': True, 'customerPickup': False, 'shipmentDestinationType': None,
                    'ShipFromAddress': {}, 'ShipToAddress': {},
                    'PackageArray': {'Package': [package_v200(shipment_date)]},
                }]},
            }]},
        }]},
        'ServiceMessageArray': None,
    }


def packages_v100(resp):
    return [n.SalesOrderArray.SalesOrder[0].ShipmentLocationArray.ShipmentLocation[0].PackageArray.Package[0]
            for n in resp.OrderShipmentNotificationArray.OrderShipmentNotification]


def test_v100_answer_with_packages_without_shipment_date_validates():
    dated, no_date, no_date_either = packages_v100(
        GetOrderShipmentNotificationResponse.model_validate(response_v100()))

    assert dated.shipmentDate.isoformat() == '2026-11-30T00:00:00'
    assert no_date.shipmentDate is None
    assert no_date_either.shipmentDate is None


def test_v100_missing_shipment_date_is_null_in_json():
    dumped = GetOrderShipmentNotificationResponse.model_validate(response_v100()).model_dump(mode='json')
    pkg = dumped['OrderShipmentNotificationArray']['OrderShipmentNotification'][1]['SalesOrderArray'][
        'SalesOrder'][0]['ShipmentLocationArray']['ShipmentLocation'][0]['PackageArray']['Package'][0]
    assert pkg['shipmentDate'] is None


def test_v200_answer_with_a_package_without_shipment_date_validates():
    resp = GetOrderShipmentNotificationResponseV200.model_validate(response_v200(None))
    pkg = resp.OrderShipmentNotificationArray.OrderShipmentNotification[0].SalesOrderArray.SalesOrder[0] \
        .ShipmentArray.Shipment[0].PackageArray.Package[0]
    assert pkg.shipmentDate is None


@pytest.mark.parametrize('model, data', [(Package, package_v100), (PackageV200, package_v200)])
@pytest.mark.parametrize('missing', [None, '', '   '])
def test_package_with_a_missing_or_blank_shipment_date_has_none(model, data, missing):
    assert model.model_validate(data(missing)).shipmentDate is None


@pytest.mark.parametrize('model, data', [(Package, package_v100), (PackageV200, package_v200)])
def test_package_without_the_shipment_date_key_has_none(model, data):
    values = data(None)
    del values['shipmentDate']
    assert model.model_validate(values).shipmentDate is None


@pytest.mark.parametrize('model, data', [(Package, package_v100), (PackageV200, package_v200)])
def test_package_with_a_shipment_date_that_is_not_a_date_still_fails(model, data):
    with pytest.raises(ValidationError) as error:
        model.model_validate(data('not a date'))
    assert error.value.errors()[0]['loc'] == ('shipmentDate',)


def test_v100_cache_round_trip_keeps_a_missing_shipment_date_missing():
    pytest.importorskip('google.protobuf')
    resp = GetOrderShipmentNotificationResponse.model_validate(response_v100())
    dated, no_date, no_date_either = packages_v100(osn_v100.from_proto(osn_v100.to_proto(resp)))

    assert dated.shipmentDate.replace(tzinfo=None).isoformat() == '2026-11-30T00:00:00'
    # It used to come back as the time of the read, which would show a shipment date nobody sent.
    assert no_date.shipmentDate is None
    assert no_date_either.shipmentDate is None
