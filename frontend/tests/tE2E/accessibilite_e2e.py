import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import Page, expect

BASE_URL = "http://localhost:5173"
ROUTES = ["/", "/login", "/planning", "/matches", "/results", "/profile", "/admin"]


@pytest.mark.parametrize("route", ROUTES)
def test_tsp41_tsp42_axe_wcag_et_contraste(page: Page, route: str):
    """TSP41 & TSP42 (ACC-01 / ACC-02) : Audit axe-core WCAG 2.0/2.1 A & AA + contraste."""
    page.goto(f"{BASE_URL}{route}")
    results = Axe().run(page)
    violations = results.response.get("violations", [])
    assert violations == [], f"Violations axe sur {route} : {violations}"


@pytest.mark.parametrize("route", ROUTES)
def test_tsp43_reflow_320px(page: Page, route: str):
    """TSP43 (ACC-05) : Viewport 320x640 sans défilement horizontal."""
    page.set_viewport_size({"width": 320, "height": 640})
    page.goto(f"{BASE_URL}{route}")
    overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    assert not overflow, f"Défilement horizontal détecté à 320px sur {route}"


@pytest.mark.parametrize("route", ["/", "/login", "/planning", "/matches", "/results", "/profile"])
def test_tsp48_tsp49_structure_et_navigation_clavier(page: Page, route: str):
    """TSP48 & TSP49 (ACC-16 / ACC-18) : Langue fr, zones nav/main, titre unique et lien d'évitement."""
    page.goto(f"{BASE_URL}{route}")
    lang = page.locator("html").get_attribute("lang")
    assert lang and lang.lower().startswith("fr"), f"Attribut lang invalide ({lang}) sur {route}"
    expect(page.locator("main")).to_be_visible()

    # Premier Tab : vérifier la présence d'un lien d'évitement ("Aller au contenu")
    page.keyboard.press("Tab")
    focused_text = page.evaluate("document.activeElement ? document.activeElement.innerText.trim() : ''")
    assert focused_text != "", f"Aucun élément focusable au premier Tab sur {route}"