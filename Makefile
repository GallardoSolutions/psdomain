activate:
	pyenv activate psdomain

# Regenerates the *_pb2.py modules from the .proto files next to them. The compiler comes from grpcio-tools
# 1.80.0 (protobuf 6.31.1) and not from the protoc on PATH: code from a newer protoc refuses to load on the
# protobuf runtime that this package allows.
.PHONY: proto
proto:
	cd src/psdomain && uv run --no-project --with grpcio-tools==1.80.0 --with 'protobuf<7' \
		python -m grpc_tools.protoc -I. --python_out=. $$(find proto -name '*.proto')
	find src/psdomain/proto -name '*_pb2.py' -exec perl -pi -e 's/^from proto\./from psdomain.proto./' {} +
