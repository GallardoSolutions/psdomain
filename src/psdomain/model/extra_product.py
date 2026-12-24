"""
Product Detail Models of the PSRESTful API

``ExtraProductV1`` is the answer of ``GET /extra/v1/products/{extra_id}`` and ``ExtraProductV2`` the one of
``GET /extra/v2/products/{extra_id}``: the supplier's product, PSRESTful's own fields and what ``expand`` asked for.
``CombinedPPC`` is ``combined_ppc`` of v2 and the answer of ``GET /extra/v2/products/{extra_id}/ppcs``.

They are not PromoStandards objects: only the PSRESTful API has them.
"""
from datetime import datetime
from decimal import Decimal

from pydantic import Field

from . import ppc
from .base import ConfigurationType, FobArray, PriceType, PSBaseModel, UOM
from .inventory.v_1_2_1 import InventoryLevelsResponseV121
from .inventory.v_2_0_0 import InventoryLevelsResponseV200
from .media_content import MediaContentDetailsResponse
from .product_data.v_2_0_0 import ProductV200

# A field named after its type annotates through an alias, since its default (None) shadows the class in the
# class namespace. See product_data/common.py.
_FobArray = FobArray


# --- Combined prices ---

class CombinedPartPrice(PSBaseModel):
    """One price tier of a part with its List, Net and Customer prices.

    A price is None when its type was not asked for, failed, or has no such tier. None is not zero.
    """
    minQuantity: int
    discountCode: str | None = None
    listPrice: Decimal | None = None
    netPrice: Decimal | None = None
    customerPrice: Decimal | None = None
    priceUom: UOM
    priceEffectiveDate: datetime | None = None
    priceExpiryDate: datetime | None = None


class CombinedPartPriceArray(PSBaseModel):
    PartPrice: list[CombinedPartPrice]


class CombinedPart(ppc.Part):
    PartPriceArray: CombinedPartPriceArray | None


class CombinedPartArray(PSBaseModel):
    Part: list[CombinedPart]


class CombinedChargePrice(PSBaseModel):
    """One price row of a charge with its List, Net and Customer prices. None is not zero."""
    xMinQty: int
    xUom: UOM
    yMinQty: int
    yUom: ppc.DecorationUomType
    listPrice: Decimal | None = None
    netPrice: Decimal | None = None
    customerPrice: Decimal | None = None
    discountCode: str | None = None
    repeatListPrice: Decimal | None = None
    repeatNetPrice: Decimal | None = None
    repeatCustomerPrice: Decimal | None = None
    repeatDiscountCode: str | None = None
    priceEffectiveDate: datetime | None = None
    priceExpiryDate: datetime | None = None


class CombinedChargePriceArray(PSBaseModel):
    ChargePrice: list[CombinedChargePrice]


class CombinedCharge(ppc.Charge):
    ChargePriceArray: CombinedChargePriceArray | None


class CombinedChargeArray(PSBaseModel):
    Charge: list[CombinedCharge]


class CombinedDecoration(ppc.Decoration):
    ChargeArray: CombinedChargeArray | None


class CombinedDecorationArray(PSBaseModel):
    Decoration: list[CombinedDecoration]


class CombinedLocation(ppc.Location):
    DecorationArray: CombinedDecorationArray | None


class CombinedLocationArray(PSBaseModel):
    Location: list[CombinedLocation]


class CombinedPPCError(PSBaseModel):
    """A price call that failed (``code`` is None) or that the supplier answered with an error."""
    priceType: PriceType
    configurationType: ConfigurationType
    code: int | None = None
    description: str


class CombinedPPC(PSBaseModel):
    """The List, Net and Customer prices of a product in one answer."""
    PartArray: CombinedPartArray | None = None
    LocationArray: CombinedLocationArray | None = None
    productId: str | None = None
    currency: str
    FobArray: _FobArray | None = None
    errors: list[CombinedPPCError] | None = Field(
        None, description='The price calls that failed, so "no price" can be told apart from "the call failed". '
                          'None when there are none.')


# --- Product detail ---

class NormalizedCategoryRef(PSBaseModel):
    id: int
    name: str
    slug: str


class NormalizedSubcategoryRef(PSBaseModel):
    """The node of PSRESTful's category tree that a product belongs to."""
    id: int
    name: str
    slug: str
    category: NormalizedCategoryRef


class DecorationCapability(PSBaseModel):
    """A decoration method approved for the product. One that is not listed is not known to be possible."""
    slug: str
    name: str
    source: str
    sourceName: str = ''
    confidence: float | None = None


class TaxonomyCategory(PSBaseModel):
    id: str | int  # Google uses int, Shopify uses str
    name: str


class Classifications(PSBaseModel):
    """The product's category in the taxonomies of other platforms."""
    id: int
    name: str
    list_price: Decimal | None = None
    shopify: TaxonomyCategory | None = None
    google: TaxonomyCategory | None = None
    amazon: TaxonomyCategory | None = None
    avalara: TaxonomyCategory | None = None
    taxjar: TaxonomyCategory | None = None


class ExtraProductBase(ProductV200):
    """What both versions have. An expansion is None when it was not asked for or when it failed."""
    extra_id: int
    supplier_code: str
    # ProductV200.main_category is a property (the first category the supplier sent), so the stored one has
    # another name here. In the JSON it is main_category.
    stored_main_category: str | None = Field(None, alias='main_category')
    status: str | None = None
    normalized_subcategory: NormalizedSubcategoryRef | None = None
    classifications: Classifications | None = None
    decorationCapabilities: list[DecorationCapability] = Field(default_factory=list)
    synced: bool | None = None
    medias: MediaContentDetailsResponse | None = None
    inventory: InventoryLevelsResponseV121 | InventoryLevelsResponseV200 | None = None


class ExtraProductV1(ExtraProductBase):
    """Answer of ``GET /extra/v1/products/{extra_id}``, where ``normalized_subcategory`` is always None."""
    brand_id: int | None = None
    brand_name: str | None = None
    list_decorated_ppc: ppc.ConfigurationAndPricingResponse | None = None
    list_blank_ppc: ppc.ConfigurationAndPricingResponse | None = None
    net_decorated_ppc: ppc.ConfigurationAndPricingResponse | None = None
    net_blank_ppc: ppc.ConfigurationAndPricingResponse | None = None
    customer_blank_ppc: ppc.ConfigurationAndPricingResponse | None = None
    customer_decorated_ppc: ppc.ConfigurationAndPricingResponse | None = None


class ExtraProductV2(ExtraProductBase):
    """Answer of ``GET /extra/v2/products/{extra_id}``."""
    combined_ppc: CombinedPPC | None = None
