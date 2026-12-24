"""
Company Data Service Models

Pydantic models for the PromoStandards Company Data service, with the names of its WSDL
(``paymentTermsName``, ``PaymentTermsArray``), like the models of the other services.

These models first had snake_case names and plain lists (``payment_terms_name``, ``payment_terms``).
Those names still work to build a model, read it and assign to it, and give a DeprecationWarning.
``model_dump()`` and ``model_dump_json()`` write the WSDL names only.
"""
from __future__ import annotations

import re
import typing
import warnings

from pydantic import model_validator

from .base import PSBaseModel, ServiceMessageArray, ServiceMessageResponse


def _warn(cls, old, new):
    # 3: the line that used the old name
    warnings.warn(f'{cls.__name__}.{old} is deprecated, use {new}', DeprecationWarning, stacklevel=3)


def _old_name(old, new):
    """Property for a field that only changed its name."""
    def get(self):
        _warn(type(self), old, new)
        return getattr(self, new)

    def set_(self, value):
        _warn(type(self), old, new)
        setattr(self, new, value)

    return property(get, set_, doc=f'Deprecated: use {new}.')


def _old_list(old, new, array, item):
    """Property for a plain list that is now the only field of an ``...Array`` model."""
    def get(self):
        _warn(type(self), old, f'{new}.{item}')
        if getattr(self, new) is None:
            # The old field was always a list, so what a caller appends to it must stay in the model.
            setattr(self, new, array(**{item: []}))
        return getattr(getattr(self, new), item)

    def set_(self, value):
        _warn(type(self), old, f'{new}.{item}')
        setattr(self, new, array.model_construct(**{item: value}))

    return property(get, set_, doc=f'Deprecated: use {new}.{item}.')


class _Model(PSBaseModel):
    """Keeps the names these models had before they took the ones of the WSDL."""
    # old list -> the field that has it now
    _old_lists: typing.ClassVar[dict[str, str]] = {}
    # old name -> (new name, the item's name in the array or None)
    _renamed: typing.ClassVar[dict[str, tuple[str, str | None]]] = {}

    @classmethod
    def __pydantic_init_subclass__(cls, **kwargs):
        super().__pydantic_init_subclass__(**kwargs)
        arrays = {new: old for old, new in cls._old_lists.items()}
        cls._renamed = {}
        for new in cls.model_fields:
            if new in arrays:
                array = globals()[new]
                old, item = arrays[new], next(iter(array.model_fields))
                setattr(cls, old, _old_list(old, new, array, item))
            else:
                old, item = re.sub(r'(?<!^)(?=[A-Z])', '_', new).lower(), None
                if old == new:
                    continue
                setattr(cls, old, _old_name(old, new))
            cls._renamed[old] = (new, item)

    @model_validator(mode='before')
    @classmethod
    def _accept_old_names(cls, data):
        if isinstance(data, cls):
            return data
        if not isinstance(data, dict):
            # from_attributes: an object that may have the old names
            names = [*cls.model_fields, *cls._renamed]
            data = {name: getattr(data, name) for name in names if hasattr(data, name)} or data
            if not isinstance(data, dict):
                return data
        used = [old for old in cls._renamed if old in data]
        if not used:
            return data
        data = dict(data)
        for old in used:
            new, item = cls._renamed[old]
            value = data.pop(old)
            warnings.warn(f'{cls.__name__}.{old} is deprecated, use {new}', DeprecationWarning, stacklevel=3)
            if new not in data:
                data[new] = value if item is None else ({item: value} if value else None)
        return data


_ServiceMessageArray = ServiceMessageArray


class _Response(_Model, ServiceMessageResponse):
    _old_lists = {'service_messages': 'ServiceMessageArray'}

    ServiceMessageArray: _ServiceMessageArray | None = None


# A field named after its type annotates through an alias (_Contact), since its default (None) shadows
# the class in the class namespace. See product_data/common.py.


class Address(_Model):
    """Physical address information."""
    addressName: str | None = None
    attentionTo: str | None = None
    address1: str | None = None
    address2: str | None = None
    address3: str | None = None
    city: str | None = None
    region: str | None = None
    postalCode: str | None = None
    country: str | None = None


_Address = Address


class Phone(_Model):
    """Phone contact information."""
    phoneType: str | None = None
    phoneNumber: str | None = None
    phoneExtension: str | None = None


_Phone = Phone


class PhoneArray(PSBaseModel):
    Phone: list[_Phone]


_PhoneArray = PhoneArray


class Contact(_Model):
    """Contact information for a person."""
    _old_lists = {'phones': 'PhoneArray'}

    contactName: str | None = None
    contactDepartment: str | None = None
    contactRole: str | None = None
    contactTitle: str | None = None
    physicalLocationId: str | None = None
    businessLineId: str | None = None
    PhoneArray: _PhoneArray | None = None
    email: str | None = None


_Contact = Contact


class ContactArray(PSBaseModel):
    Contact: list[_Contact]


_ContactArray = ContactArray


class Identifier(_Model):
    """Business identifier (e.g., tax ID, DUNS number)."""
    identifierType: str | None = None
    identifierNumber: str | None = None
    country: str | None = None
    startDate: str | None = None
    expiryDate: str | None = None


_Identifier = Identifier


class IdentifierArray(PSBaseModel):
    Identifier: list[_Identifier]


_IdentifierArray = IdentifierArray


class Brand(_Model):
    """Brand information."""
    brandId: str | None = None
    brandName: str | None = None
    brandLogoUrl: str | None = None


_Brand = Brand


class BrandArray(PSBaseModel):
    Brand: list[_Brand]


_BrandArray = BrandArray


class BusinessLine(_Model):
    """Business line within a company."""
    _old_lists = {'identifiers': 'IdentifierArray', 'brands': 'BrandArray'}

    businessLineId: str | None = None
    name: str | None = None
    website: str | None = None
    logoUrl: str | None = None
    Contact: _Contact | None = None
    IdentifierArray: _IdentifierArray | None = None
    BrandArray: _BrandArray | None = None


_BusinessLine = BusinessLine


class BusinessLineArray(PSBaseModel):
    BusinessLine: list[_BusinessLine]


_BusinessLineArray = BusinessLineArray


class CompanyData(_Model):
    """Main company data model."""
    _old_lists = {'identifiers': 'IdentifierArray', 'business_lines': 'BusinessLineArray'}

    name: str | None = None
    website: str | None = None
    logoUrl: str | None = None
    Contact: _Contact | None = None
    IdentifierArray: _IdentifierArray | None = None
    BusinessLineArray: _BusinessLineArray | None = None


_CompanyData = CompanyData


class BusinessCharacteristic(_Model):
    """Business characteristic or capability."""
    businessCharacteristicCategory: str | None = None
    businessCharacteristicName: str | None = None
    businessCharacteristicDescription: str | None = None


_BusinessCharacteristic = BusinessCharacteristic


class BusinessCharacteristicArray(PSBaseModel):
    BusinessCharacteristic: list[_BusinessCharacteristic]


_BusinessCharacteristicArray = BusinessCharacteristicArray


class Certification(_Model):
    """Company certification information."""
    certificationCategory: str | None = None
    certificationName: str | None = None
    certificationNumber: str | None = None
    startDate: str | None = None
    expiryDate: str | None = None
    certificationDescription: str | None = None
    certificationUrl: str | None = None
    certificationBodyUrl: str | None = None


_Certification = Certification


class CertificationArray(PSBaseModel):
    Certification: list[_Certification]


_CertificationArray = CertificationArray


class PaymentMethod(_Model):
    """Accepted payment method."""
    paymentMethodType: str | None = None
    paymentMethodName: str | None = None
    paymentMethodDescription: str | None = None
    paymentMethodSurcharge: float | None = None


_PaymentMethod = PaymentMethod


class PaymentMethodArray(PSBaseModel):
    PaymentMethod: list[_PaymentMethod]


_PaymentMethodArray = PaymentMethodArray


class PaymentTerms(_Model):
    """Payment terms offered."""
    paymentTermsName: str | None = None
    paymentTermsAnchor: str | None = None
    paymentDueDays: int | None = None
    paymentDiscount: float | None = None
    paymentDiscountDays: int | None = None


_PaymentTerms = PaymentTerms


class PaymentTermsArray(PSBaseModel):
    PaymentTerms: list[_PaymentTerms]


_PaymentTermsArray = PaymentTermsArray


class PhysicalLocation(_Model):
    """Physical location (warehouse, office, etc.)."""
    physicalLocationId: str | None = None
    Address: _Address | None = None
    fobId: str | None = None
    inventoryLocationId: str | None = None
    businessLineId: str | None = None
    defaultShippingMethodId: str | None = None


_PhysicalLocation = PhysicalLocation


class PhysicalLocationArray(PSBaseModel):
    PhysicalLocation: list[_PhysicalLocation]


class PhysicalLocationIdArray(PSBaseModel):
    physicalLocationId: list[str]


_PhysicalLocationArray = PhysicalLocationArray
_PhysicalLocationIdArray = PhysicalLocationIdArray


class Policy(_Model):
    """Company policy information."""
    policyCategory: str | None = None
    policyName: str | None = None
    policyDescription: str | None = None
    startDate: str | None = None
    expiryDate: str | None = None


_Policy = Policy


class PolicyArray(PSBaseModel):
    Policy: list[_Policy]


_PolicyArray = PolicyArray


class PromoStandardsService(_Model):
    """Available PromoStandards service."""
    promoStandardsServiceType: str | None = None
    wsVersion: str | None = None


_PromoStandardsService = PromoStandardsService


class PromoStandardsServiceArray(PSBaseModel):
    PromoStandardsService: list[_PromoStandardsService]


_PromoStandardsServiceArray = PromoStandardsServiceArray


class PromoStandardsServiceDetail(_Model):
    """Detailed PromoStandards service information."""
    promoStandardsServiceType: str | None = None
    wsVersion: str | None = None
    endpointUrl: str | None = None
    wsdlUrl: str | None = None
    environment: str | None = None
    country: str | None = None


_PromoStandardsServiceDetail = PromoStandardsServiceDetail


class PromoStandardsServiceDetailArray(PSBaseModel):
    PromoStandardsServiceDetail: list[_PromoStandardsServiceDetail]


_PromoStandardsServiceDetailArray = PromoStandardsServiceDetailArray


class ShippingMethod(_Model):
    """Shipping method offered."""
    _old_lists = {'physical_location_ids': 'PhysicalLocationIdArray'}

    shippingMethodId: str | None = None
    shippingMethodName: str | None = None
    isDefaultShippingMethod: bool | None = False
    shippingMethodCarrier: str | None = None
    shippingMethodService: str | None = None
    shippingAccountType: str | None = None
    PhysicalLocationIdArray: _PhysicalLocationIdArray | None = None


_ShippingMethod = ShippingMethod


class ShippingMethodArray(PSBaseModel):
    ShippingMethod: list[_ShippingMethod]


class ServiceMethodArray(PSBaseModel):
    serviceMethod: list[str]


_ShippingMethodArray = ShippingMethodArray
_ServiceMethodArray = ServiceMethodArray


# Response models

class GetCompanyDataResponse(_Response):
    """Response for GetCompanyData endpoint."""
    CompanyData: _CompanyData | None = None


class GetAvailablePromoStandardsServicesResponse(_Response):
    """Response for GetAvailablePromoStandardsServices endpoint."""
    _old_lists = {**_Response._old_lists, 'promo_standards_services': 'PromoStandardsServiceArray'}

    PromoStandardsServiceArray: _PromoStandardsServiceArray | None = None


class GetPromoStandardsServiceDetailsResponse(_Response):
    """Response for GetPromoStandardsServiceDetails endpoint."""
    _old_lists = {**_Response._old_lists, 'promo_standards_service_details': 'PromoStandardsServiceDetailArray'}

    PromoStandardsServiceDetailArray: _PromoStandardsServiceDetailArray | None = None


class GetBusinessCharacteristicsResponse(_Response):
    """Response for GetBusinessCharacteristics endpoint."""
    _old_lists = {**_Response._old_lists, 'business_characteristics': 'BusinessCharacteristicArray'}

    BusinessCharacteristicArray: _BusinessCharacteristicArray | None = None


class GetCertificationsResponse(_Response):
    """Response for GetCertifications endpoint."""
    _old_lists = {**_Response._old_lists, 'certifications': 'CertificationArray'}

    CertificationArray: _CertificationArray | None = None


class GetContactsResponse(_Response):
    """Response for GetContacts endpoint."""
    _old_lists = {**_Response._old_lists, 'contacts': 'ContactArray'}

    ContactArray: _ContactArray | None = None


class GetPaymentMethodsResponse(_Response):
    """Response for GetPaymentMethods endpoint."""
    _old_lists = {**_Response._old_lists, 'payment_methods': 'PaymentMethodArray'}

    PaymentMethodArray: _PaymentMethodArray | None = None


class GetPaymentTermsResponse(_Response):
    """Response for GetPaymentTerms endpoint."""
    _old_lists = {**_Response._old_lists, 'payment_terms': 'PaymentTermsArray'}

    PaymentTermsArray: _PaymentTermsArray | None = None


class GetPhysicalLocationsResponse(_Response):
    """Response for GetPhysicalLocations endpoint."""
    _old_lists = {**_Response._old_lists, 'physical_locations': 'PhysicalLocationArray'}

    PhysicalLocationArray: _PhysicalLocationArray | None = None


class GetPoliciesResponse(_Response):
    """Response for GetPolicies endpoint."""
    _old_lists = {**_Response._old_lists, 'policies': 'PolicyArray'}

    PolicyArray: _PolicyArray | None = None


class GetShippingMethodsResponse(_Response):
    """Response for GetShippingMethods endpoint."""
    _old_lists = {**_Response._old_lists, 'shipping_methods': 'ShippingMethodArray'}

    ShippingMethodArray: _ShippingMethodArray | None = None


class GetServiceMethodsResponse(_Response):
    """Response for GetServiceMethods endpoint."""
    _old_lists = {**_Response._old_lists, 'service_methods': 'ServiceMethodArray'}

    ServiceMethodArray: _ServiceMethodArray | None = None
