"""The product details of the PSRESTful API, to and from their messages. Every value here is made up."""
import json
from decimal import Decimal

import pytest

from psdomain.converters import api
from psdomain.converters.extraproduct import v1, v2
from psdomain.model import CombinedPPC, ExtraProductV1, ExtraProductV2, InventoryLevelsResponseV121, \
    InventoryLevelsResponseV200, ProductV200
from psdomain.model.product_data.common import ProductPart
from psdomain.proto.extraproduct import v1_pb2, v2_pb2


def nulls(model, **values):
    return {**{name: None for name, field in model.model_fields.items() if field.is_required()}, **values}


def part(part_id, **values):
    return nulls(ProductPart, partId=part_id, description=['Mug'], **values)


PRICES = {
    'Configuration': {
        'productId': 'P1', 'currency': 'USD', 'priceType': 'List', 'FobArray': None, 'LocationArray': None,
        'PartArray': {'Part': [{
            'partId': 'P1-RED', 'partDescription': None, 'partGroup': 1, 'nextPartGroup': None,
            'partGroupRequired': True, 'partGroupDescription': None, 'ratio': '1', 'defaultPart': None,
            'LocationIdArray': None, 'PartPriceArray': {'PartPrice': [
                {'minQuantity': 1, 'price': '1.50', 'discountCode': 'A', 'priceUom': 'EA',
                 'priceEffectiveDate': None, 'priceExpiryDate': None}]}}]}},
    'ErrorMessage': None,
}
INVENTORY_V200 = {'Inventory': {'productId': 'P1', 'PartInventoryArray': {'PartInventory': [
    {'partId': 'P1-RED', 'mainPart': True, 'partColor': 'Red', 'labelSize': None, 'partDescription': 'Mug',
     'quantityAvailable': {'Quantity': {'uom': 'EA', 'value': '0'}}, 'manufacturedItem': False, 'buyToOrder': False,
     'replenishmentLeadTime': 3, 'attributeSelection': None, 'lastModified': None,
     'InventoryLocationArray': None}]}}, 'ServiceMessageArray': None}
INVENTORY_V121 = {'productID': 'P1', 'ProductVariationInventoryArray': None, 'errorMessage': 'No results'}
BASE = {
    'productId': 'P1', 'productName': 'Mug', 'description': ['A mug'],
    'ProductPartArray': {'ProductPart': [part('P1-RED', map='19.9900'), part('P1-BLUE'), part('P1-BLACK', map='0')]},
    'extra_id': 7, 'supplier_code': 'ACME', 'main_category': 'Drinkware', 'status': 'active',
    'decorationCapabilities': [
        {'slug': 'dtf', 'name': 'DTF', 'source': 'model', 'sourceName': 'm-1', 'confidence': 0.97},
        {'slug': 'laser', 'name': 'Laser', 'source': 'human', 'sourceName': '', 'confidence': None}],
    'classifications': {'id': 3, 'name': 'Mugs', 'list_price': '1.50', 'shopify': {'id': 'hg-1-2', 'name': 'Mugs'},
                        'google': {'id': 2169, 'name': 'Mugs'}, 'amazon': None, 'avalara': None, 'taxjar': None},
}
COMBINED = {
    'productId': 'P1', 'currency': 'USD',
    'FobArray': {'Fob': [{'fobId': '1', 'fobPostalCode': None}]},
    'PartArray': {'Part': [{
        'partId': 'P1-RED', 'partDescription': '', 'partGroup': 1, 'nextPartGroup': None, 'partGroupRequired': True,
        'partGroupDescription': None, 'ratio': '1.0', 'defaultPart': False,
        'LocationIdArray': {'LocationId': [{'locationId': 5}]},
        'PartPriceArray': {'PartPrice': [
            {'minQuantity': 1, 'discountCode': None, 'listPrice': '1.50', 'netPrice': '0', 'customerPrice': None,
             'priceUom': 'EA', 'priceEffectiveDate': '2026-01-01T00:00:00', 'priceExpiryDate': None}]}}]},
    'LocationArray': {'Location': [{
        'locationId': 5, 'locationName': None, 'decorationsIncluded': 1, 'defaultLocation': True, 'maxDecoration': 2,
        'minDecoration': 1, 'locationRank': None, 'DecorationArray': {'Decoration': [{
            'decorationId': 9, 'decorationName': 'Screen', 'decorationGeometry': 'Rectangle',
            'decorationHeight': '2.50', 'decorationWidth': None, 'decorationDiameter': None,
            'decorationUom': 'Inches', 'allowSubForDefaultLocation': None, 'allowSubForDefaultMethod': False,
            'itemPartQuantityLTM': 0, 'decorationUnitsIncluded': 1, 'decorationUnitsIncludedUom': 'Colors',
            'decorationUnitsMax': None, 'defaultDecoration': True, 'leadTime': 5, 'rushLeadTime': None,
            'ChargeArray': {'Charge': [{
                'chargeId': 4, 'chargeName': 'Setup', 'chargeType': 'Setup', 'chargeDescription': '',
                'chargesAppliesLTM': None, 'chargesPerLocation': 1, 'chargesPerColor': None,
                'ChargePriceArray': {'ChargePrice': [
                    {'xMinQty': 1, 'xUom': 'EA', 'yMinQty': 1, 'yUom': 'Colors', 'listPrice': '55.00',
                     'repeatListPrice': '0.00', 'repeatNetPrice': None}]}}]}}]}}]},
    'errors': [{'priceType': 'Customer', 'configurationType': 'Blank', 'code': None, 'description': 'Timed out'}],
}


def detail(model, **values):
    return model.model_validate_json(json.dumps(nulls(model, **{**BASE, **values})))


def back(response):
    return api.from_bytes(api.to_proto(response).SerializeToString(), type(response))


@pytest.mark.parametrize('model', [ExtraProductV1, ExtraProductV2])
@pytest.mark.parametrize('expansions', [
    {}, {'inventory': INVENTORY_V200}, {'inventory': INVENTORY_V121},
    {'medias': {'MediaContentArray': None, 'errorMessage': {'code': 160, 'description': 'No results'}}},
], ids=['none', 'inventory 2.0.0', 'inventory 1.2.1', 'medias'])
def test_what_both_versions_have(model, expansions):
    before = detail(model, **expansions)
    after = back(before)
    assert after == before
    assert [str(p.map) for p in after.ProductPartArray.ProductPart] == ['19.9900', 'None', '0']
    assert after.stored_main_category == 'Drinkware'
    # Google's id is a number and Shopify's a text, as in the JSON
    assert (after.classifications.google.id, after.classifications.shopify.id) == (2169, 'hg-1-2')


def test_each_inventory_version_comes_back_as_its_own():
    assert type(back(detail(ExtraProductV1, inventory=INVENTORY_V200)).inventory) is InventoryLevelsResponseV200
    assert type(back(detail(ExtraProductV1, inventory=INVENTORY_V121)).inventory) is InventoryLevelsResponseV121


@pytest.mark.parametrize('name', v1.PRICES)
def test_v1_prices_come_back_in_their_own_field(name):
    before = detail(ExtraProductV1, brand_id=0, brand_name='Mugly', **{name: PRICES})
    message = api.to_proto(before)
    assert [n for n in v1.PRICES if message.HasField(n)] == [name]
    after = v1.from_proto(message)
    assert after == before
    assert (after.brand_id, after.brand_name) == (0, 'Mugly')


def test_every_price_and_expansion_of_the_model_is_converted():
    wrapped = {'product', 'map_prices', 'extra_id', 'supplier_code', 'main_category', 'status',
               'decoration_capabilities', 'synced', 'classifications', 'medias', 'inventory'}
    own = set(v1_pb2.ExtraProduct.DESCRIPTOR.fields_by_name) - wrapped
    assert own == {'brand_id', 'brand_name', *v1.PRICES}
    own = set(v2_pb2.ExtraProduct.DESCRIPTOR.fields_by_name) - wrapped
    assert own == {'normalized_subcategory', 'combined_ppc'}


def test_not_asked_for_is_not_the_same_as_answered_with_nothing():
    nothing = {'Configuration': None, 'ErrorMessage': None}
    after = back(detail(ExtraProductV1, list_blank_ppc=nothing, inventory=None,
                        medias={'MediaContentArray': None, 'errorMessage': None}))
    assert after.list_blank_ppc is not None and after.list_blank_ppc.Configuration is None
    assert after.medias is not None and after.medias.MediaContentArray is None
    assert after.net_blank_ppc is after.inventory is None
    # A failed inventory is never zero stock
    message = v1_pb2.ExtraProduct()
    message.CopyFrom(api.to_proto(detail(ExtraProductV1)))
    message.inventory.SetInParent()
    assert v1.from_proto(message).inventory is None


@pytest.mark.parametrize('synced', [None, False, True])
def test_synced_is_null_without_a_shop(synced):
    assert back(detail(ExtraProductV2, synced=synced)).synced is synced


def test_v2():
    before = detail(ExtraProductV2, combined_ppc=COMBINED, normalized_subcategory={
        'id': 1, 'name': 'Mugs', 'slug': 'mugs', 'category': {'id': 2, 'name': 'Drinkware', 'slug': 'drinkware'}})
    after = back(before)
    assert after == before
    assert after.combined_ppc.model_dump_json() == before.combined_ppc.model_dump_json()


def test_combined_prices_lose_nothing():
    before = CombinedPPC.model_validate_json(json.dumps(COMBINED))
    after = back(before)
    assert after.model_dump_json() == before.model_dump_json()
    price = after.PartArray.Part[0].PartPriceArray.PartPrice[0]
    # A free part is not one without a price
    assert (str(price.listPrice), price.netPrice, price.customerPrice) == ('1.50', Decimal(0), None)


def test_combined_prices_without_errors():
    message = api.to_proto(CombinedPPC.model_validate_json(json.dumps({**COMBINED, 'errors': None})))
    assert v2.combined_ppc_from_proto(message).errors is None


def test_a_location_id_sent_as_a_text():
    prices = CombinedPPC.model_validate_json(json.dumps(COMBINED))
    prices.PartArray.Part[0].LocationIdArray.LocationId[0].locationId = '5'
    assert back(prices).PartArray.Part[0].LocationIdArray.LocationId[0].locationId == 5


def test_an_application_can_have_its_own_class():
    class Mine(ExtraProductV1):
        note: str = 'mine'

    after = v1.from_proto(api.to_proto(detail(ExtraProductV1, list_blank_ppc=PRICES)), Mine)
    assert type(after) is Mine
    assert after.list_blank_ppc.Configuration.PartArray.Part[0].partId == 'P1-RED'


def test_the_detail_is_a_product():
    after = back(detail(ExtraProductV2))
    assert isinstance(after, ProductV200)
    assert [p.partId for p in after.ProductPartArray.ProductPart] == ['P1-RED', 'P1-BLUE', 'P1-BLACK']
