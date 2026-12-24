"""What the messages of both product details have in common."""
from decimal import Decimal

from psdomain.converters.inventory import v121 as inventory_v121, v200 as inventory_v200
from psdomain.converters.media import v110 as media_v110
from psdomain.converters.mirror import mirror_from_proto, mirror_to_proto
from psdomain.converters.product import v200 as product_v200
from psdomain.model.extra_product import Classifications, DecorationCapability, ExtraProductBase, TaxonomyCategory
from psdomain.model.inventory.v_1_2_1 import InventoryLevelsResponseV121
from psdomain.model.product_data.v_2_0_0 import ProductV200


def optional(message, name: str):
    """The field's value, or None when it is not set."""
    return getattr(message, name) if message.HasField(name) else None


def _classifications_to_proto(found: Classifications, message) -> None:
    message.id = found.id
    message.name = found.name
    if found.list_price is not None:
        message.list_price = str(found.list_price)
    if found.shopify is not None:
        message.shopify.id = str(found.shopify.id)
        message.shopify.name = found.shopify.name
    if found.google is not None:
        message.google.id = int(found.google.id)
        message.google.name = found.google.name


def _classifications_from_proto(message) -> Classifications:
    shopify, google = optional(message, 'shopify'), optional(message, 'google')
    return Classifications(
        id=message.id,
        name=message.name,
        list_price=optional(message, 'list_price'),
        shopify=TaxonomyCategory(id=shopify.id, name=shopify.name) if shopify else None,
        google=TaxonomyCategory(id=google.id, name=google.name) if google else None,
    )


def _inventory_to_proto(inventory, message) -> None:
    if isinstance(inventory, InventoryLevelsResponseV121):
        message.v121.CopyFrom(inventory_v121.to_proto(inventory))
    else:
        message.v200.CopyFrom(inventory_v200.to_proto(inventory))


def _inventory_from_proto(message):
    answer = message.WhichOneof('answer')
    if answer == 'v121':
        return inventory_v121.from_proto(message.v121)
    if answer == 'v200':
        return inventory_v200.from_proto(message.v200)
    return None


def fill_base(message, found: ExtraProductBase) -> None:
    """Write to the message the fields that both versions have."""
    from psdomain.proto.extraproduct import v1_pb2
    from psdomain.proto.product import v200_pb2

    message.product.CopyFrom(product_v200.product_to_proto(found, v200_pb2))
    seen = set()
    for part in found.ProductPartArray.ProductPart if found.ProductPartArray else []:
        if part.map is not None and part.partId not in seen:
            seen.add(part.partId)
            message.map_prices.add(part_id=part.partId, price=str(part.map))
    message.extra_id = found.extra_id
    message.supplier_code = found.supplier_code
    if found.stored_main_category is not None:
        message.main_category = found.stored_main_category
    if found.status is not None:
        message.status = found.status
    if found.synced is not None:
        message.synced = found.synced
    for capability in found.decorationCapabilities:
        message.decoration_capabilities.append(mirror_to_proto(capability, v1_pb2.DecorationCapability))
    if found.classifications is not None:
        _classifications_to_proto(found.classifications, message.classifications)
    if found.medias is not None:
        message.medias.CopyFrom(media_v110.to_proto(found.medias))
    if found.inventory is not None:
        _inventory_to_proto(found.inventory, message.inventory)


def read_base(message) -> dict:
    """The fields that both versions have, to build the model with."""
    product = product_v200.product_from_proto(message.product)
    prices = {price.part_id: price.price for price in message.map_prices}
    for part in product.ProductPartArray.ProductPart if product.ProductPartArray else []:
        if part.partId in prices:
            part.map = Decimal(prices[part.partId])
    classifications, medias = optional(message, 'classifications'), optional(message, 'medias')
    inventory = optional(message, 'inventory')
    return {
        **{name: getattr(product, name) for name in ProductV200.model_fields},
        'extra_id': message.extra_id,
        'supplier_code': message.supplier_code,
        'main_category': optional(message, 'main_category'),
        'status': optional(message, 'status'),
        'synced': optional(message, 'synced'),
        'decorationCapabilities': [mirror_from_proto(capability, DecorationCapability)
                                   for capability in message.decoration_capabilities],
        'classifications': _classifications_from_proto(classifications) if classifications is not None else None,
        'medias': media_v110.from_proto(medias) if medias is not None else None,
        'inventory': _inventory_from_proto(inventory) if inventory is not None else None,
    }
