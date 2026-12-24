"""``GET /extra/v1/products/{extra_id}``: ExtraProductV1 <-> psrestful.extra.v1.ExtraProduct."""
from psdomain.converters.extraproduct.base import fill_base, optional, read_base
from psdomain.converters.ppc import v100 as ppc_v100
from psdomain.model.extra_product import ExtraProductV1
from psdomain.proto.extraproduct import v1_pb2

PRICES = ('list_decorated_ppc', 'list_blank_ppc', 'net_decorated_ppc', 'net_blank_ppc', 'customer_blank_ppc',
          'customer_decorated_ppc')


def to_proto(product: ExtraProductV1) -> v1_pb2.ExtraProduct:
    message = v1_pb2.ExtraProduct()
    fill_base(message, product)
    if product.brand_id is not None:
        message.brand_id = product.brand_id
    if product.brand_name is not None:
        message.brand_name = product.brand_name
    for name in PRICES:
        prices = getattr(product, name)
        if prices is not None:
            getattr(message, name).CopyFrom(ppc_v100.config_and_pricing_to_proto(prices))
    return message


def from_proto[T](message: v1_pb2.ExtraProduct, model: type[T] = ExtraProductV1) -> T:
    """Convert the message to ``model``, which can be an application's own class with the same fields."""
    data = read_base(message)
    for name in PRICES:
        prices = optional(message, name)
        data[name] = ppc_v100.config_and_pricing_from_proto(prices) if prices is not None else None
    return model(**data, brand_id=optional(message, 'brand_id'), brand_name=optional(message, 'brand_name'))
