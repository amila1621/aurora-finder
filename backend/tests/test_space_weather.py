from app.modules.space_weather.client import classify_xray_flux


def test_classify_xray_flux_x_class():
    assert classify_xray_flux(1e-4) == "X"
    assert classify_xray_flux(5e-4) == "X"


def test_classify_xray_flux_m_class():
    assert classify_xray_flux(1e-5) == "M"
    assert classify_xray_flux(9.9e-5) == "M"


def test_classify_xray_flux_c_class():
    assert classify_xray_flux(1e-6) == "C"
    assert classify_xray_flux(9.9e-6) == "C"


def test_classify_xray_flux_b_class():
    assert classify_xray_flux(1e-7) == "B"
    assert classify_xray_flux(9.9e-7) == "B"


def test_classify_xray_flux_below_b_class():
    assert classify_xray_flux(1e-9) == "A"
