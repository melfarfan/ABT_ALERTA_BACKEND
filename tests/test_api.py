"""Tests de la API: auth, RBAC, denuncias y auditoría."""


def test_health(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_login_invalido(client, db):
    resp = client.post("/auth/login",
                       json={"username": "nadie", "password": "malamala"})
    assert resp.status_code == 401


def test_rutas_protegidas_requieren_token(client):
    assert client.get("/denuncias/").status_code == 401
    assert client.get("/auditoria/").status_code == 401


def test_crear_denuncia_publica_y_gestionarla(client, token_admin):
    headers = {"Authorization": f"Bearer {token_admin}"}

    # 1. denuncia pública (sin token): ejecuta el pipeline
    resp = client.post("/denuncias/", json={
        "canal": "web",
        "descripcion": "Desmonte ilegal con topadoras en la zona",
        "latitud": -16.36, "longitud": -60.95,
        "nombre_denunciante": "Vecino",
    })
    assert resp.status_code == 201
    cuerpo = resp.json()
    assert cuerpo["categoria"] == "desmonte"
    ticket = cuerpo["ticket_id"]

    # 2. integridad de la cadena de custodia
    resp = client.get(f"/denuncias/verificar/{ticket}")
    assert resp.status_code == 200
    assert resp.json()["integro"] is True

    # 3. gestión interna: cambiar estado + comentario
    resp = client.patch(f"/denuncias/{ticket}/estado", headers=headers,
                        json={"estado": "en_atencion",
                              "comentario": "Equipo en camino"})
    assert resp.status_code == 200
    assert resp.json()["estado"] == "en_atencion"

    resp = client.get(f"/denuncias/{ticket}/comentarios", headers=headers)
    assert len(resp.json()) == 1

    # 4. la acción quedó auditada
    resp = client.get("/auditoria/", headers=headers)
    acciones = [a["accion"] for a in resp.json()]
    assert "actualizar" in acciones


def test_rbac_operador_no_gestiona_usuarios(client, db, token_admin):
    headers_admin = {"Authorization": f"Bearer {token_admin}"}
    resp = client.post("/usuarios/", headers=headers_admin, json={
        "username": "operador1", "email": "op@abt.gob.bo",
        "password": "operador123", "nombre_completo": "Operador Uno",
        "rol": "operador",
    })
    assert resp.status_code == 201

    login = client.post("/auth/login", json={
        "username": "operador1", "password": "operador123",
    })
    token_op = login.json()["access_token"]
    headers_op = {"Authorization": f"Bearer {token_op}"}

    # operador NO puede crear usuarios ni ver auditoría
    assert client.get("/usuarios/", headers=headers_op).status_code == 403
    assert client.get("/auditoria/", headers=headers_op).status_code == 403
    # pero SÍ puede listar denuncias
    assert client.get("/denuncias/", headers=headers_op).status_code == 200
