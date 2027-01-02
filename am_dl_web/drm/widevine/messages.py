import base64
from importlib.resources import files

from google.protobuf import descriptor_pool, message_factory

_pool = descriptor_pool.DescriptorPool()
_pool.AddSerializedFile(base64.b64decode(files(__package__).joinpath('messages.b64').read_text('ascii')))


def message(name):
    return message_factory.GetMessageClass(_pool.FindMessageTypeByName(name))


CencHeader = message('WidevineCencHeader')
SignedLicenseRequest = message('SignedLicenseRequest')
SignedLicense = message('SignedLicense')
AES_CTR = CencHeader.DESCRIPTOR.enum_values_by_name['AESCTR'].number
LICENSE_REQUEST = SignedLicenseRequest.DESCRIPTOR.enum_values_by_name['LICENSE_REQUEST'].number
CONTENT_KEY = _pool.FindMessageTypeByName('License.KeyContainer').enum_values_by_name['CONTENT'].number
NEW_REQUEST = _pool.FindMessageTypeByName('LicenseRequest').enum_values_by_name['NEW'].number
DEFAULT_LICENSE = _pool.FindEnumTypeByName('LicenseType').values_by_name['DEFAULT'].number
PROTOCOL_VERSION = _pool.FindEnumTypeByName('ProtocolVersion').values_by_name['CURRENT'].number
