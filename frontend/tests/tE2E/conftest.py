import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://localhost:5173"  # À adapter selon votre application


@pytest.fixture
def player_page(page: Page) -> Page:
    """Retourne une page authentifiée en tant que joueur."""
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email").fill("joueur@exemple.fr")
    page.get_by_label("Mot de passe").fill("MotDePasseValide123!")
    page.get_by_role("button", name="Se connecter").click()
    expect(page).not_to_have_url(f"{BASE_URL}/login")
    return page


@pytest.fixture
def admin_page(page: Page) -> Page:
    """Retourne une page authentifiée en tant qu'administrateur."""
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email").fill("admin@exemple.fr")
    page.get_by_label("Mot de passe").fill("AdminMotDePasse123!")
    page.get_by_role("button", name="Se connecter").click()
    expect(page).not_to_have_url(f"{BASE_URL}/login")
    return page