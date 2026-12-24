"""
Converters of the product details of the PSRESTful API, and of the combined prices.

Usage:
    from psdomain.converters.extraproduct import v1, v2
    proto = v1.to_proto(extra_product)
    extra_product = v1.from_proto(proto_message)

An expansion that is None is not set in the message, and the other way around.

The combined prices of v2 and PSRESTful's own fields lose nothing. The product, medias, inventory and the prices of
v1 are the older messages, read by their own converters, so next to the JSON:

- A null text or list is an empty one, or the other way around.
- Times are in UTC. Those of the product, the inventory and the prices come back without a time zone.
- A price of v1 is a double: 1.50 can come back as 1.5. Compare prices as decimals, not as texts.
- A repeat price of v1, a lead time of the inventory or a size of a media that is zero comes back as None.
- An inventory quantity has only its whole part, and a ratio of 0 is 1.
- A Configuration has no fobPostalCode. Those of its FobArray are there.
"""
