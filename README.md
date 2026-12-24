# psdomain
Domain Model for PromoStandards in Python

## Protobuf answers of the PSRESTful API

The [PSRESTful API](https://psrestful.com) answers JSON. The same data is there in protobuf for who asks for it with
`Accept: application/protobuf`. For Order Status, Order Shipment Notification, Invoice, Company Data and the product
details (`/extra/v1/products/{extra_id}`, `/extra/v2/products/{extra_id}` and its `/ppcs`), `psdomain.converters.api`
reads those answers into the same models as the JSON:

```python
from psdomain.converters import api
from psdomain.model import GetOrderStatusResponseV200

if response.headers['content-type'] in ('application/protobuf', 'application/x-protobuf'):
    answer = api.from_bytes(response.content, GetOrderStatusResponseV200)
else:
    answer = GetOrderStatusResponseV200.model_validate_json(response.content)
```

An error of the API is always JSON.

The messages of all the services are in the package, for other languages too: `psdomain/proto/<service>/*.proto`.
