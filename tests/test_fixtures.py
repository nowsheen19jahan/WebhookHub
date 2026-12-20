def test_tenant_and_api_key_fixtures(tenant, api_key):
    assert tenant.id is not None
    assert tenant.name == "WebhookHub Test Tenant"

    assert api_key.startswith("wh_live_")