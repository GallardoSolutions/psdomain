"""Product fields that the message didn't have at first, in both versions."""
import pytest

from psdomain.converters.product import v100, v200
from psdomain.model.product_data.v_1_0_0 import ProductResponseV100
from psdomain.model.product_data.v_2_0_0 import ProductResponseV200
from psdomain.proto.product import v100_pb2

PRODUCT = {
    'productId': 'P1',
    'productName': 'Mug',
    'description': ['A mug'],
    'websiteUrl': 'https://supplier.example/P1',
    'unspscCommodityCode': 49101600,
    'imprintSize': '2" x 2"',
    'defaultSetUpCharge': '50.00',
    'defaultRunCharge': '0.25',
    'ProductPriceGroupArray': {'ProductPriceGroup': [
        {'groupName': 'List', 'currency': 'USD', 'description': 'US', 'ProductPriceArray': {'ProductPrice': [
            {'quantityMin': 1, 'quantityMax': 11, 'price': '1.50', 'discountCode': 'A'},
            {'quantityMin': 12, 'quantityMax': None, 'price': '1.25', 'discountCode': None}]}},
        {'groupName': 'List', 'currency': 'CAD', 'description': None, 'ProductPriceArray': {'ProductPrice': [
            {'quantityMin': 1, 'quantityMax': None, 'price': '2.10', 'discountCode': None}]}},
    ]},
    'LocationDecorationArray': {'LocationDecoration': [
        {'locationName': 'Front', 'maxImprintColors': 4, 'decorationName': 'Screen',
         'locationDecorationComboDefault': True, 'priceIncludes': False}]},
    'FobPointArray': {'FobPoint': [
        {'fobId': '1', 'fobCity': 'Miami', 'fobState': 'FL', 'fobPostalCode': '33101', 'fobCountry': 'US'}]},
    'ProductPartArray': {'ProductPart': [
        {'partId': 'P1-RED', 'description': [], 'websiteUrl': 'https://supplier.example/P1-RED',
         **dict.fromkeys(['countryOfOrigin', 'primaryMaterial', 'shape', 'leadTime', 'unspsc', 'gtin',
                          'isRushService', 'endDate', 'effectiveDate', 'isCloseout', 'isCaution', 'cautionComment',
                          'nmfcCode', 'nmfcDescription', 'nmfcNumber', 'isOnDemand', 'isHazmat', 'primaryColor',
                          'ColorArray', 'SpecificationArray', 'ApparelSize', 'Dimension', 'ProductPackagingArray',
                          'ShippingPackageArray'])}]},
}
NEW = ['websiteUrl', 'unspscCommodityCode', 'imprintSize', 'defaultSetUpCharge', 'defaultRunCharge',
       'ProductPriceGroupArray', 'LocationDecorationArray', 'FobPointArray']


def response(cls, messages, product):
    fields = cls.model_fields['Product'].annotation.__args__[0].model_fields
    missing = {name: None for name, field in fields.items() if field.is_required()}
    return cls.model_validate({messages: None, 'Product': {**missing, **product}})


@pytest.mark.parametrize('conv, cls, messages', [
    (v100, ProductResponseV100, 'ErrorMessage'), (v200, ProductResponseV200, 'ServiceMessageArray')])
def test_round_trip(conv, cls, messages):
    before = response(cls, messages, PRODUCT)
    message = conv.product_response_to_proto(before)
    after = conv.product_response_from_proto(type(message).FromString(message.SerializeToString()))

    for name in NEW:
        assert getattr(after.Product, name) == getattr(before.Product, name) is not None, name
    assert after.Product.ProductPartArray.ProductPart[0].websiteUrl == 'https://supplier.example/P1-RED'


def test_v100_flat_prices_stay_as_they_were():
    """Readers that don't know `price_groups` still get the first group's prices."""
    message = v100.product_response_to_proto(response(ProductResponseV100, 'ErrorMessage', PRODUCT))
    assert [p.price for p in message.product.prices] == ['1.50', '1.25']


def test_a_v100_message_without_the_new_fields():
    message = v100_pb2.GetProductResponseV100(product=v100_pb2.ProductV100(
        product_id='P1', product_name='Mug', prices=[v100_pb2.ProductPriceV100(quantity_min=1, price='1.50')]))
    product = v100.product_response_from_proto(message).Product
    assert [getattr(product, name) for name in NEW] == [None] * len(NEW)
