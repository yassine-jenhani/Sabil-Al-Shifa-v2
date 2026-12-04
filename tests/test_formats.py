from app.domain.formats import g_l, mg_vers_g_l


def test_g_l():
    assert [g_l(x) for x in (130, 52, 100, 5, 340)] == ["1,30", "0,52", "1,00", "0,05", "3,40"]


def test_mg_vers_g_l():
    assert [mg_vers_g_l(x) for x in (130, 62, 5, 340)] == [1.3, 0.62, 0.05, 3.4]
