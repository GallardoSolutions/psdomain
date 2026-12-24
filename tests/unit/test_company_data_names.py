"""The Company Data models have the names of the WSDL, and the names they had before still work."""
import warnings
from types import SimpleNamespace

import pytest

from psdomain.converters.companydata import v100
from psdomain.model import company_data as cd
from psdomain.model.base import ServiceMessage, ServiceMessageArray

RESPONSES = [
    cls for name, cls in vars(cd).items()
    if name.startswith('Get') and name.endswith('Response')
]

COMPANY = {
    'CompanyData': {
        'name': 'Acme',
        'logoUrl': 'https://acme.example/logo.png',
        'Contact': {'contactName': 'Jane', 'PhoneArray': {'Phone': [{'phoneType': 'Main', 'phoneNumber': '555'}]}},
        'IdentifierArray': {'Identifier': [{'identifierType': 'DUNS', 'identifierNumber': '1'}]},
        'BusinessLineArray': {'BusinessLine': [
            {'businessLineId': 'B1', 'BrandArray': {'Brand': [{'brandId': 'R1', 'brandName': 'Roadrunner'}]}},
        ]},
    },
    'ServiceMessageArray': None,
}


@pytest.fixture
def no_deprecations():
    with warnings.catch_warnings():
        warnings.simplefilter('error', DeprecationWarning)
        yield


def test_wsdl_names_round_trip(no_deprecations):
    response = cd.GetCompanyDataResponse.model_validate(COMPANY)

    assert response.CompanyData.Contact.PhoneArray.Phone[0].phoneNumber == '555'
    assert response.model_dump(exclude_unset=True) == COMPANY
    assert cd.GetCompanyDataResponse.model_validate_json(response.model_dump_json()) == response
    assert v100.from_proto(v100.to_proto(response)) == response


def test_response_helpers():
    assert len(RESPONSES) == 12
    for cls in RESPONSES:
        assert cls().is_ok
        answer = cls.not_supported()
        assert not answer.is_ok
        assert answer.ServiceMessageArray.ServiceMessage[0].code == 125


def test_old_names_build_the_same_model():
    with pytest.warns(DeprecationWarning, match='PaymentTerms.payment_terms_name is deprecated, use paymentTermsName'):
        old = cd.GetPaymentTermsResponse(
            payment_terms=[cd.PaymentTerms(payment_terms_name='Net 30', payment_due_days=30)],
            service_messages=[ServiceMessage(code=1, description='d', severity='Error')],
        )
    assert old == cd.GetPaymentTermsResponse(
        PaymentTermsArray={'PaymentTerms': [{'paymentTermsName': 'Net 30', 'paymentDueDays': 30}]},
        ServiceMessageArray=ServiceMessageArray(
            ServiceMessage=[ServiceMessage(code=1, description='d', severity='Error')]),
    )


def test_old_names_in_nested_dicts():
    with pytest.warns(DeprecationWarning):
        response = cd.GetCompanyDataResponse.model_validate({
            'company_data': {
                'name': 'Acme',
                'logo_url': 'https://acme.example/logo.png',
                'contact': {'contact_name': 'Jane', 'phones': [{'phone_type': 'Main', 'phone_number': '555'}]},
                'identifiers': [{'identifier_type': 'DUNS', 'identifier_number': '1'}],
                'business_lines': [{'business_line_id': 'B1', 'brands': [
                    {'brand_id': 'R1', 'brand_name': 'Roadrunner'}]}],
            },
            'service_messages': [],
        })
    assert response == cd.GetCompanyDataResponse.model_validate(COMPANY)


def test_old_names_from_attributes():
    with pytest.warns(DeprecationWarning):
        terms = cd.PaymentTerms.model_validate(SimpleNamespace(payment_terms_name='Net 30', payment_due_days=30))
    assert terms == cd.PaymentTerms(paymentTermsName='Net 30', paymentDueDays=30)
    assert cd.PaymentTerms.model_validate(SimpleNamespace(paymentTermsName='Net 30')).paymentTermsName == 'Net 30'


@pytest.mark.filterwarnings('ignore::DeprecationWarning')
def test_every_old_name_reads_and_assigns():
    # The names of the message, which the models had before.
    from psdomain.proto.companydata import companydata_pb2
    checked = 0
    for name, message in companydata_pb2.DESCRIPTOR.message_types_by_name.items():
        if name.endswith('Request') or name == 'ServiceMessage':
            continue
        cls = getattr(cd, name)
        for field in message.fields:
            model = cls()
            value = getattr(model, field.name)
            assert value == ([] if field.is_repeated else False if field.type == field.TYPE_BOOL else None), field.name
            marker = ['x'] if field.is_repeated else 'x'
            setattr(model, field.name, marker)
            assert getattr(model, field.name) == marker, field.name
            checked += 1
    assert checked > 80


@pytest.mark.filterwarnings('ignore::DeprecationWarning')
def test_what_is_appended_to_an_old_list_stays_in_the_model():
    contact = cd.Contact()
    contact.phones.append(cd.Phone(phoneNumber='555'))
    assert contact.PhoneArray.Phone[0].phoneNumber == '555'


@pytest.mark.filterwarnings('ignore::DeprecationWarning')
def test_the_new_name_wins():
    terms = cd.PaymentTerms(paymentTermsName='new', payment_terms_name='old')
    assert terms.paymentTermsName == 'new'


def test_a_warning_points_at_the_caller():
    with pytest.warns(DeprecationWarning) as caught:
        cd.PaymentTerms().payment_terms_name
        cd.PaymentTerms(payment_terms_name='Net 30')
        cd.PaymentTerms.model_validate({'payment_terms_name': 'Net 30'})
    assert [w.filename for w in caught] == [__file__] * 3


def test_converters_use_the_wsdl_names(no_deprecations):
    pairs = [
        (cd.GetContactsResponse(ContactArray={'Contact': [{'contactName': 'Jane'}]}),
         v100.get_contacts_to_proto, v100.get_contacts_from_proto),
        (cd.GetPhysicalLocationsResponse(PhysicalLocationArray={'PhysicalLocation': [
            {'physicalLocationId': '1', 'Address': {'addressName': 'HQ', 'address1': '1 Main', 'postalCode': '33101'}}
        ]}), v100.get_physical_locations_to_proto, v100.get_physical_locations_from_proto),
        (cd.GetShippingMethodsResponse(ShippingMethodArray={'ShippingMethod': [
            {'shippingMethodId': '1', 'isDefaultShippingMethod': True,
             'PhysicalLocationIdArray': {'physicalLocationId': ['1', '2']}}
        ]}), v100.get_shipping_methods_to_proto, v100.get_shipping_methods_from_proto),
        (cd.GetCertificationsResponse(CertificationArray={'Certification': [{'certificationName': 'ISO'}]}),
         v100.get_certifications_to_proto, v100.get_certifications_from_proto),
        (cd.GetAvailablePromoStandardsServicesResponse(PromoStandardsServiceArray={'PromoStandardsService': [
            {'promoStandardsServiceType': 'INV', 'wsVersion': '2.0.0'}
        ]}), v100.get_available_promo_standards_services_to_proto,
         v100.get_available_promo_standards_services_from_proto),
    ]
    for response, to_proto, from_proto in pairs:
        assert from_proto(to_proto(response)) == response
    # A missing flag is false in the message.
    to_proto = v100.get_shipping_methods_to_proto
    method = {'shippingMethodId': '1', 'isDefaultShippingMethod': None}
    assert not to_proto(cd.GetShippingMethodsResponse(ShippingMethodArray={'ShippingMethod': [method]})
                        ).shipping_methods[0].is_default_shipping_method
