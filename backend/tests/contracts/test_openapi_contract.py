from app.main import app


def test_projects_create_openapi_contract():
    schema = app.openapi()
    operation = schema["paths"]["/api/v1/projects"]["post"]

    request_schema = operation["requestBody"]["content"]["application/json"]["schema"]
    response_schema = operation["responses"]["201"]["content"]["application/json"][
        "schema"
    ]

    assert request_schema == {"$ref": "#/components/schemas/ProjectCreate"}
    assert response_schema == {"$ref": "#/components/schemas/Project"}

    project_create = schema["components"]["schemas"]["ProjectCreate"]
    assert project_create["required"] == ["name"]
    assert project_create["properties"]["name"]["minLength"] == 1
    assert project_create["properties"]["name"]["maxLength"] == 100


def test_projects_list_openapi_contract():
    schema = app.openapi()
    operation = schema["paths"]["/api/v1/projects"]["get"]
    response_schema = operation["responses"]["200"]["content"]["application/json"][
        "schema"
    ]

    assert response_schema["type"] == "array"
    assert response_schema["items"] == {"$ref": "#/components/schemas/Project"}
