def test_sante(banc):
    assert banc(demo=False).client.get("/sante").json() == {"ok": True}
