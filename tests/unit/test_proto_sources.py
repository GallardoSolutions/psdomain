"""The .proto files in the package are the ones its modules are generated from (`make proto`)."""
import importlib
from importlib.resources import files
from pathlib import Path

import grpc_tools
import pytest
from google.protobuf import descriptor_pb2
from grpc_tools import protoc

ROOT = Path(str(files('psdomain')))
MODULES = sorted((ROOT / 'proto').rglob('*_pb2.py'))
SOURCES = sorted((ROOT / 'proto').rglob('*.proto'))


def test_every_module_has_its_source():
    assert SOURCES
    assert [m.with_name(m.name.replace('_pb2.py', '.proto')) for m in MODULES] == SOURCES


@pytest.fixture(scope='module')
def compiled(tmp_path_factory):
    out = tmp_path_factory.mktemp('protos') / 'all.binpb'
    google = Path(grpc_tools.__file__).parent / '_proto'
    names = [str(s.relative_to(ROOT)) for s in SOURCES]
    assert protoc.main(['protoc', f'-I{ROOT}', f'-I{google}', f'--descriptor_set_out={out}', *names]) == 0
    descriptors = descriptor_pb2.FileDescriptorSet.FromString(out.read_bytes())
    return {f.name: f for f in descriptors.file}


@pytest.mark.parametrize('source', SOURCES, ids=lambda s: str(s.relative_to(ROOT)))
def test_module_matches_its_source(source, compiled):
    name = str(source.relative_to(ROOT))
    module = importlib.import_module('psdomain.' + name.removesuffix('.proto').replace('/', '.') + '_pb2')
    expected = descriptor_pb2.FileDescriptorProto()
    module.DESCRIPTOR.CopyToProto(expected)
    source_file = compiled[name]
    for f in (expected, source_file):
        for message in f.message_type:
            for field in message.field:
                field.ClearField('json_name')
    assert source_file == expected
