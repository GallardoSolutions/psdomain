"""
Company Data v1.0.0 Pydantic <-> Proto converters.

Usage:
    from psdomain.converters.companydata import v100 as cd_conv

    # Pydantic -> Proto
    proto_response = cd_conv.to_proto(pydantic_response)

    # Proto -> Pydantic
    pydantic_response = cd_conv.from_proto(proto_response)
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from psdomain.model.company_data import (
    Address,
    Phone,
    Contact,
    Identifier,
    Brand,
    BusinessLine,
    CompanyData,
    BusinessCharacteristic,
    Certification,
    PaymentMethod,
    PaymentTerms,
    PhysicalLocation,
    Policy,
    PromoStandardsService,
    PromoStandardsServiceDetail,
    ShippingMethod,
    BrandArray,
    BusinessLineArray,
    CertificationArray,
    ContactArray,
    IdentifierArray,
    PhoneArray,
    PhysicalLocationArray,
    PhysicalLocationIdArray,
    PromoStandardsServiceArray,
    ShippingMethodArray,
    GetCompanyDataResponse,
    GetAvailablePromoStandardsServicesResponse,
    GetCertificationsResponse,
    GetContactsResponse,
    GetPhysicalLocationsResponse,
    GetShippingMethodsResponse,
)
from psdomain.model.base import ServiceMessage, ServiceMessageArray
from psdomain.converters.base import proto_str_or_none, pydantic_str_or_empty

if TYPE_CHECKING:
    from psdomain.proto.companydata import companydata_pb2 as proto


def _items(array, name: str) -> list:
    """The list inside an ``...Array`` model, empty when the array is missing."""
    return getattr(array, name) if array else []


def _array(array_class, items: list):
    """An ``...Array`` model, or None when there are no items: the messages can't tell the two apart."""
    return array_class(**{next(iter(array_class.model_fields)): items}) if items else None


# --- Basic model converters ---

def address_to_proto(addr: Address, proto_module) -> 'proto.Address':
    return proto_module.Address(
        address_name=pydantic_str_or_empty(addr.addressName),
        attention_to=pydantic_str_or_empty(addr.attentionTo),
        address1=pydantic_str_or_empty(addr.address1),
        address2=pydantic_str_or_empty(addr.address2),
        address3=pydantic_str_or_empty(addr.address3),
        city=pydantic_str_or_empty(addr.city),
        region=pydantic_str_or_empty(addr.region),
        postal_code=pydantic_str_or_empty(addr.postalCode),
        country=pydantic_str_or_empty(addr.country),
    )


def address_from_proto(p) -> Address:
    return Address(
        addressName=proto_str_or_none(p.address_name),
        attentionTo=proto_str_or_none(p.attention_to),
        address1=proto_str_or_none(p.address1),
        address2=proto_str_or_none(p.address2),
        address3=proto_str_or_none(p.address3),
        city=proto_str_or_none(p.city),
        region=proto_str_or_none(p.region),
        postalCode=proto_str_or_none(p.postal_code),
        country=proto_str_or_none(p.country),
    )


def phone_to_proto(phone: Phone, proto_module) -> 'proto.Phone':
    return proto_module.Phone(
        phone_type=pydantic_str_or_empty(phone.phoneType),
        phone_number=pydantic_str_or_empty(phone.phoneNumber),
        phone_extension=pydantic_str_or_empty(phone.phoneExtension),
    )


def phone_from_proto(p) -> Phone:
    return Phone(
        phoneType=proto_str_or_none(p.phone_type),
        phoneNumber=proto_str_or_none(p.phone_number),
        phoneExtension=proto_str_or_none(p.phone_extension),
    )


def contact_to_proto(contact: Contact, proto_module) -> 'proto.Contact':
    result = proto_module.Contact(
        contact_name=pydantic_str_or_empty(contact.contactName),
        contact_department=pydantic_str_or_empty(contact.contactDepartment),
        contact_role=pydantic_str_or_empty(contact.contactRole),
        contact_title=pydantic_str_or_empty(contact.contactTitle),
        physical_location_id=pydantic_str_or_empty(contact.physicalLocationId),
        business_line_id=pydantic_str_or_empty(contact.businessLineId),
        email=pydantic_str_or_empty(contact.email),
    )
    for phone in _items(contact.PhoneArray, 'Phone'):
        result.phones.append(phone_to_proto(phone, proto_module))
    return result


def contact_from_proto(p) -> Contact:
    return Contact(
        contactName=proto_str_or_none(p.contact_name),
        contactDepartment=proto_str_or_none(p.contact_department),
        contactRole=proto_str_or_none(p.contact_role),
        contactTitle=proto_str_or_none(p.contact_title),
        physicalLocationId=proto_str_or_none(p.physical_location_id),
        businessLineId=proto_str_or_none(p.business_line_id),
        PhoneArray=_array(PhoneArray, [phone_from_proto(ph) for ph in p.phones]),
        email=proto_str_or_none(p.email),
    )


def identifier_to_proto(ident: Identifier, proto_module) -> 'proto.Identifier':
    return proto_module.Identifier(
        identifier_type=pydantic_str_or_empty(ident.identifierType),
        identifier_number=pydantic_str_or_empty(ident.identifierNumber),
        country=pydantic_str_or_empty(ident.country),
        start_date=pydantic_str_or_empty(ident.startDate),
        expiry_date=pydantic_str_or_empty(ident.expiryDate),
    )


def identifier_from_proto(p) -> Identifier:
    return Identifier(
        identifierType=proto_str_or_none(p.identifier_type),
        identifierNumber=proto_str_or_none(p.identifier_number),
        country=proto_str_or_none(p.country),
        startDate=proto_str_or_none(p.start_date),
        expiryDate=proto_str_or_none(p.expiry_date),
    )


def brand_to_proto(brand: Brand, proto_module) -> 'proto.Brand':
    return proto_module.Brand(
        brand_id=pydantic_str_or_empty(brand.brandId),
        brand_name=pydantic_str_or_empty(brand.brandName),
        brand_logo_url=pydantic_str_or_empty(brand.brandLogoUrl),
    )


def brand_from_proto(p) -> Brand:
    return Brand(
        brandId=proto_str_or_none(p.brand_id),
        brandName=proto_str_or_none(p.brand_name),
        brandLogoUrl=proto_str_or_none(p.brand_logo_url),
    )


def business_line_to_proto(bl: BusinessLine, proto_module) -> 'proto.BusinessLine':
    result = proto_module.BusinessLine(
        business_line_id=pydantic_str_or_empty(bl.businessLineId),
        name=pydantic_str_or_empty(bl.name),
        website=pydantic_str_or_empty(bl.website),
        logo_url=pydantic_str_or_empty(bl.logoUrl),
    )
    if bl.Contact:
        result.contact.CopyFrom(contact_to_proto(bl.Contact, proto_module))
    for ident in _items(bl.IdentifierArray, 'Identifier'):
        result.identifiers.append(identifier_to_proto(ident, proto_module))
    for brand in _items(bl.BrandArray, 'Brand'):
        result.brands.append(brand_to_proto(brand, proto_module))
    return result


def business_line_from_proto(p) -> BusinessLine:
    contact = contact_from_proto(p.contact) if p.HasField('contact') else None
    return BusinessLine(
        businessLineId=proto_str_or_none(p.business_line_id),
        name=proto_str_or_none(p.name),
        website=proto_str_or_none(p.website),
        logoUrl=proto_str_or_none(p.logo_url),
        Contact=contact,
        IdentifierArray=_array(IdentifierArray, [identifier_from_proto(i) for i in p.identifiers]),
        BrandArray=_array(BrandArray, [brand_from_proto(b) for b in p.brands]),
    )


def company_data_to_proto(cd: CompanyData, proto_module) -> 'proto.CompanyData':
    result = proto_module.CompanyData(
        name=pydantic_str_or_empty(cd.name),
        website=pydantic_str_or_empty(cd.website),
        logo_url=pydantic_str_or_empty(cd.logoUrl),
    )
    if cd.Contact:
        result.contact.CopyFrom(contact_to_proto(cd.Contact, proto_module))
    for ident in _items(cd.IdentifierArray, 'Identifier'):
        result.identifiers.append(identifier_to_proto(ident, proto_module))
    for bl in _items(cd.BusinessLineArray, 'BusinessLine'):
        result.business_lines.append(business_line_to_proto(bl, proto_module))
    return result


def company_data_from_proto(p) -> CompanyData:
    contact = contact_from_proto(p.contact) if p.HasField('contact') else None
    return CompanyData(
        name=proto_str_or_none(p.name),
        website=proto_str_or_none(p.website),
        logoUrl=proto_str_or_none(p.logo_url),
        Contact=contact,
        IdentifierArray=_array(IdentifierArray, [identifier_from_proto(i) for i in p.identifiers]),
        BusinessLineArray=_array(BusinessLineArray, [business_line_from_proto(bl) for bl in p.business_lines]),
    )


# --- Other model converters ---

def business_characteristic_to_proto(bc: BusinessCharacteristic, proto_module):
    return proto_module.BusinessCharacteristic(
        business_characteristic_category=pydantic_str_or_empty(bc.businessCharacteristicCategory),
        business_characteristic_name=pydantic_str_or_empty(bc.businessCharacteristicName),
        business_characteristic_description=pydantic_str_or_empty(bc.businessCharacteristicDescription),
    )


def business_characteristic_from_proto(p) -> BusinessCharacteristic:
    return BusinessCharacteristic(
        businessCharacteristicCategory=proto_str_or_none(p.business_characteristic_category),
        businessCharacteristicName=proto_str_or_none(p.business_characteristic_name),
        businessCharacteristicDescription=proto_str_or_none(p.business_characteristic_description),
    )


def certification_to_proto(cert: Certification, proto_module):
    return proto_module.Certification(
        certification_category=pydantic_str_or_empty(cert.certificationCategory),
        certification_name=pydantic_str_or_empty(cert.certificationName),
        certification_number=pydantic_str_or_empty(cert.certificationNumber),
        start_date=pydantic_str_or_empty(cert.startDate),
        expiry_date=pydantic_str_or_empty(cert.expiryDate),
        certification_description=pydantic_str_or_empty(cert.certificationDescription),
        certification_url=pydantic_str_or_empty(cert.certificationUrl),
        certification_body_url=pydantic_str_or_empty(cert.certificationBodyUrl),
    )


def certification_from_proto(p) -> Certification:
    return Certification(
        certificationCategory=proto_str_or_none(p.certification_category),
        certificationName=proto_str_or_none(p.certification_name),
        certificationNumber=proto_str_or_none(p.certification_number),
        startDate=proto_str_or_none(p.start_date),
        expiryDate=proto_str_or_none(p.expiry_date),
        certificationDescription=proto_str_or_none(p.certification_description),
        certificationUrl=proto_str_or_none(p.certification_url),
        certificationBodyUrl=proto_str_or_none(p.certification_body_url),
    )


def payment_method_to_proto(pm: PaymentMethod, proto_module):
    return proto_module.PaymentMethod(
        payment_method_type=pydantic_str_or_empty(pm.paymentMethodType),
        payment_method_name=pydantic_str_or_empty(pm.paymentMethodName),
        payment_method_description=pydantic_str_or_empty(pm.paymentMethodDescription),
        payment_method_surcharge=pm.paymentMethodSurcharge or 0.0,
    )


def payment_method_from_proto(p) -> PaymentMethod:
    return PaymentMethod(
        paymentMethodType=proto_str_or_none(p.payment_method_type),
        paymentMethodName=proto_str_or_none(p.payment_method_name),
        paymentMethodDescription=proto_str_or_none(p.payment_method_description),
        paymentMethodSurcharge=p.payment_method_surcharge if p.payment_method_surcharge else None,
    )


def payment_terms_to_proto(pt: PaymentTerms, proto_module):
    return proto_module.PaymentTerms(
        payment_terms_name=pydantic_str_or_empty(pt.paymentTermsName),
        payment_terms_anchor=pydantic_str_or_empty(pt.paymentTermsAnchor),
        payment_due_days=pt.paymentDueDays or 0,
        payment_discount=pt.paymentDiscount or 0.0,
        payment_discount_days=pt.paymentDiscountDays or 0,
    )


def payment_terms_from_proto(p) -> PaymentTerms:
    return PaymentTerms(
        paymentTermsName=proto_str_or_none(p.payment_terms_name),
        paymentTermsAnchor=proto_str_or_none(p.payment_terms_anchor),
        paymentDueDays=p.payment_due_days if p.payment_due_days else None,
        paymentDiscount=p.payment_discount if p.payment_discount else None,
        paymentDiscountDays=p.payment_discount_days if p.payment_discount_days else None,
    )


def physical_location_to_proto(pl: PhysicalLocation, proto_module):
    result = proto_module.PhysicalLocation(
        physical_location_id=pydantic_str_or_empty(pl.physicalLocationId),
        fob_id=pydantic_str_or_empty(pl.fobId),
        inventory_location_id=pydantic_str_or_empty(pl.inventoryLocationId),
        business_line_id=pydantic_str_or_empty(pl.businessLineId),
        default_shipping_method_id=pydantic_str_or_empty(pl.defaultShippingMethodId),
    )
    if pl.Address:
        result.address.CopyFrom(address_to_proto(pl.Address, proto_module))
    return result


def physical_location_from_proto(p) -> PhysicalLocation:
    address = address_from_proto(p.address) if p.HasField('address') else None
    return PhysicalLocation(
        physicalLocationId=proto_str_or_none(p.physical_location_id),
        Address=address,
        fobId=proto_str_or_none(p.fob_id),
        inventoryLocationId=proto_str_or_none(p.inventory_location_id),
        businessLineId=proto_str_or_none(p.business_line_id),
        defaultShippingMethodId=proto_str_or_none(p.default_shipping_method_id),
    )


def policy_to_proto(pol: Policy, proto_module):
    return proto_module.Policy(
        policy_category=pydantic_str_or_empty(pol.policyCategory),
        policy_name=pydantic_str_or_empty(pol.policyName),
        policy_description=pydantic_str_or_empty(pol.policyDescription),
        start_date=pydantic_str_or_empty(pol.startDate),
        expiry_date=pydantic_str_or_empty(pol.expiryDate),
    )


def policy_from_proto(p) -> Policy:
    return Policy(
        policyCategory=proto_str_or_none(p.policy_category),
        policyName=proto_str_or_none(p.policy_name),
        policyDescription=proto_str_or_none(p.policy_description),
        startDate=proto_str_or_none(p.start_date),
        expiryDate=proto_str_or_none(p.expiry_date),
    )


def promo_standards_service_to_proto(pss: PromoStandardsService, proto_module):
    return proto_module.PromoStandardsService(
        promo_standards_service_type=pydantic_str_or_empty(pss.promoStandardsServiceType),
        ws_version=pydantic_str_or_empty(pss.wsVersion),
    )


def promo_standards_service_from_proto(p) -> PromoStandardsService:
    return PromoStandardsService(
        promoStandardsServiceType=proto_str_or_none(p.promo_standards_service_type),
        wsVersion=proto_str_or_none(p.ws_version),
    )


def promo_standards_service_detail_to_proto(pssd: PromoStandardsServiceDetail, proto_module):
    return proto_module.PromoStandardsServiceDetail(
        promo_standards_service_type=pydantic_str_or_empty(pssd.promoStandardsServiceType),
        ws_version=pydantic_str_or_empty(pssd.wsVersion),
        endpoint_url=pydantic_str_or_empty(pssd.endpointUrl),
        wsdl_url=pydantic_str_or_empty(pssd.wsdlUrl),
        environment=pydantic_str_or_empty(pssd.environment),
        country=pydantic_str_or_empty(pssd.country),
    )


def promo_standards_service_detail_from_proto(p) -> PromoStandardsServiceDetail:
    return PromoStandardsServiceDetail(
        promoStandardsServiceType=proto_str_or_none(p.promo_standards_service_type),
        wsVersion=proto_str_or_none(p.ws_version),
        endpointUrl=proto_str_or_none(p.endpoint_url),
        wsdlUrl=proto_str_or_none(p.wsdl_url),
        environment=proto_str_or_none(p.environment),
        country=proto_str_or_none(p.country),
    )


def shipping_method_to_proto(sm: ShippingMethod, proto_module):
    result = proto_module.ShippingMethod(
        shipping_method_id=pydantic_str_or_empty(sm.shippingMethodId),
        shipping_method_name=pydantic_str_or_empty(sm.shippingMethodName),
        is_default_shipping_method=bool(sm.isDefaultShippingMethod),
        shipping_method_carrier=pydantic_str_or_empty(sm.shippingMethodCarrier),
        shipping_method_service=pydantic_str_or_empty(sm.shippingMethodService),
        shipping_account_type=pydantic_str_or_empty(sm.shippingAccountType),
    )
    result.physical_location_ids.extend(_items(sm.PhysicalLocationIdArray, 'physicalLocationId'))
    return result


def shipping_method_from_proto(p) -> ShippingMethod:
    return ShippingMethod(
        shippingMethodId=proto_str_or_none(p.shipping_method_id),
        shippingMethodName=proto_str_or_none(p.shipping_method_name),
        isDefaultShippingMethod=p.is_default_shipping_method,
        shippingMethodCarrier=proto_str_or_none(p.shipping_method_carrier),
        shippingMethodService=proto_str_or_none(p.shipping_method_service),
        shippingAccountType=proto_str_or_none(p.shipping_account_type),
        PhysicalLocationIdArray=_array(PhysicalLocationIdArray, list(p.physical_location_ids)),
    )


# --- ServiceMessage converters ---

def service_message_to_proto(msg: ServiceMessage, proto_module):
    return proto_module.ServiceMessage(
        code=msg.code,
        description=msg.description,
        severity=str(msg.severity) if msg.severity else ""
    )


def service_message_from_proto(p) -> ServiceMessage:
    severity_str = p.severity if p.severity else "Error"
    return ServiceMessage(
        code=p.code,
        description=p.description,
        severity=severity_str
    )


# --- Response converters (Public API) ---

def get_company_data_to_proto(response: GetCompanyDataResponse):
    """Convert pydantic GetCompanyDataResponse to proto."""
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetCompanyDataResponse()
    if response.CompanyData:
        result.company_data.CopyFrom(company_data_to_proto(response.CompanyData, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_company_data_from_proto(proto_msg) -> GetCompanyDataResponse:
    """Convert proto GetCompanyDataResponse to pydantic."""
    company_data = None
    if proto_msg.HasField('company_data'):
        company_data = company_data_from_proto(proto_msg.company_data)
    return GetCompanyDataResponse(
        CompanyData=company_data,
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )


# Convenience aliases for main endpoint
to_proto = get_company_data_to_proto
from_proto = get_company_data_from_proto


# --- Additional response converters ---

def get_available_promo_standards_services_to_proto(response: GetAvailablePromoStandardsServicesResponse):
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetAvailablePromoStandardsServicesResponse()
    for pss in _items(response.PromoStandardsServiceArray, 'PromoStandardsService'):
        result.promo_standards_services.append(promo_standards_service_to_proto(pss, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_available_promo_standards_services_from_proto(proto_msg) -> GetAvailablePromoStandardsServicesResponse:
    return GetAvailablePromoStandardsServicesResponse(
        PromoStandardsServiceArray=_array(
            PromoStandardsServiceArray, [
                promo_standards_service_from_proto(s) for s in proto_msg.promo_standards_services
            ]
        ),
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )


def get_certifications_to_proto(response: GetCertificationsResponse):
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetCertificationsResponse()
    for cert in _items(response.CertificationArray, 'Certification'):
        result.certifications.append(certification_to_proto(cert, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_certifications_from_proto(proto_msg) -> GetCertificationsResponse:
    return GetCertificationsResponse(
        CertificationArray=_array(CertificationArray, [certification_from_proto(c) for c in proto_msg.certifications]),
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )


def get_contacts_to_proto(response: GetContactsResponse):
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetContactsResponse()
    for contact in _items(response.ContactArray, 'Contact'):
        result.contacts.append(contact_to_proto(contact, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_contacts_from_proto(proto_msg) -> GetContactsResponse:
    return GetContactsResponse(
        ContactArray=_array(ContactArray, [contact_from_proto(c) for c in proto_msg.contacts]),
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )


def get_physical_locations_to_proto(response: GetPhysicalLocationsResponse):
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetPhysicalLocationsResponse()
    for loc in _items(response.PhysicalLocationArray, 'PhysicalLocation'):
        result.physical_locations.append(physical_location_to_proto(loc, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_physical_locations_from_proto(proto_msg) -> GetPhysicalLocationsResponse:
    return GetPhysicalLocationsResponse(
        PhysicalLocationArray=_array(
            PhysicalLocationArray, [physical_location_from_proto(pl) for pl in proto_msg.physical_locations]
        ),
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )


def get_shipping_methods_to_proto(response: GetShippingMethodsResponse):
    from psdomain.proto.companydata import companydata_pb2 as proto_module
    result = proto_module.GetShippingMethodsResponse()
    for sm in _items(response.ShippingMethodArray, 'ShippingMethod'):
        result.shipping_methods.append(shipping_method_to_proto(sm, proto_module))
    for msg in _items(response.ServiceMessageArray, 'ServiceMessage'):
        result.service_messages.append(service_message_to_proto(msg, proto_module))
    return result


def get_shipping_methods_from_proto(proto_msg) -> GetShippingMethodsResponse:
    return GetShippingMethodsResponse(
        ShippingMethodArray=_array(
            ShippingMethodArray, [shipping_method_from_proto(sm) for sm in proto_msg.shipping_methods]
        ),
        ServiceMessageArray=_array(
            ServiceMessageArray, [service_message_from_proto(m) for m in proto_msg.service_messages]
        ),
    )
