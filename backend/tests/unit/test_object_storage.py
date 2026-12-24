from unittest.mock import Mock

from app.core import object_storage


def test_custom_endpoint_uses_path_style_and_configured_credentials(monkeypatch):
    client = Mock()
    boto_client = Mock(return_value=client)
    monkeypatch.setattr(object_storage, "boto3", Mock(client=boto_client))
    monkeypatch.setattr(object_storage.settings, "object_storage_enabled", True)
    monkeypatch.setattr(object_storage.settings, "object_storage_bucket", "jkaiverse")
    monkeypatch.setattr(
        object_storage.settings,
        "object_storage_endpoint",
        "http://seaweedfs:8333",
    )
    monkeypatch.setattr(
        object_storage.settings, "object_storage_access_key", "local-s3-user"
    )
    monkeypatch.setattr(
        object_storage.settings, "object_storage_secret_key", "local-s3-password"
    )
    object_storage._client.cache_clear()

    try:
        assert object_storage._client() is client
    finally:
        object_storage._client.cache_clear()

    options = boto_client.call_args.kwargs
    assert options["endpoint_url"] == "http://seaweedfs:8333"
    assert options["aws_access_key_id"] == "local-s3-user"
    assert options["aws_secret_access_key"] == "local-s3-password"
    assert options["config"].s3 == {"addressing_style": "path"}
