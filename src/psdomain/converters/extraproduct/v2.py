"""``GET /extra/v2/products/{extra_id}`` and its ``/ppcs``: ExtraProductV2 and CombinedPPC <-> psrestful.extra.v2."""
from psdomain.converters.extraproduct.base import fill_base, optional, read_base
from psdomain.converters.mirror import mirror_from_proto, mirror_to_proto
from psdomain.model.extra_product import CombinedPPC, ExtraProductV2, NormalizedSubcategoryRef
from psdomain.proto.extraproduct import v2_pb2


def combined_ppc_to_proto(prices: CombinedPPC) -> v2_pb2.CombinedPpc:
    return mirror_to_proto(prices, v2_pb2.CombinedPpc, CombinedPPC)


def combined_ppc_from_proto(message: v2_pb2.CombinedPpc) -> CombinedPPC:
    return mirror_from_proto(message, CombinedPPC)


def to_proto(product: ExtraProductV2) -> v2_pb2.ExtraProduct:
    message = v2_pb2.ExtraProduct()
    fill_base(message, product)
    if product.normalized_subcategory is not None:
        message.normalized_subcategory.CopyFrom(
            mirror_to_proto(product.normalized_subcategory, v2_pb2.NormalizedSubcategory))
    if product.combined_ppc is not None:
        message.combined_ppc.CopyFrom(combined_ppc_to_proto(product.combined_ppc))
    return message


def from_proto[T](message: v2_pb2.ExtraProduct, model: type[T] = ExtraProductV2) -> T:
    """Convert the message to ``model``, which can be an application's own class with the same fields."""
    subcategory, prices = optional(message, 'normalized_subcategory'), optional(message, 'combined_ppc')
    return model(
        **read_base(message),
        normalized_subcategory=(mirror_from_proto(subcategory, NormalizedSubcategoryRef)
                                if subcategory is not None else None),
        combined_ppc=combined_ppc_from_proto(prices) if prices is not None else None,
    )
