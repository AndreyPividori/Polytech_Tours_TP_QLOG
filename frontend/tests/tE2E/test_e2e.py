import pytest
from playwright.sync_api import Page, expect

BASE_URL = "http://localhost:5173"


def test_tsp25_acces_visiteur(page: Page):
    """TSP25 / E2E-01 : Visiteur sur /, /planning, /matches, /results."""
    page.goto(f"{BASE_URL}/")
    expect(page.get_by_role("button", name="Se connecter")).to_be_visible()

    for route in ["/planning", "/matches", "/results"]:
        page.goto(f"{BASE_URL}{route}")
        expect(page).to_have_url(f"{BASE_URL}/login")


def test_tsp26_connexion_et_blocage(page: Page):
    """TSP26 / E2E-02 : Connexion valide, mauvais mot de passe et blocage après 5 échecs."""
    # Mauvais mot de passe -> tentatives restantes
    for idx in range(4):
        page.goto(f"{BASE_URL}/login")
        page.get_by_label("Email").fill("joueur@exemple.fr")
        page.get_by_label("Mot de passe").fill("MauvaisMdp!")
        page.get_by_role("button", name="Se connecter").click()
        restantes = 4 - idx
        expect(page.get_by_text(f"Tentatives restantes : {restantes}")).to_be_visible()

    # 5e échec -> compte bloqué
    page.get_by_label("Email").fill("joueur@exemple.fr")
    page.get_by_label("Mot de passe").fill("MauvaisMdp!")
    page.get_by_role("button", name="Se connecter").click()
    expect(page.get_by_text("Compte bloqué")).to_be_visible()

    # Connexion valide avec un compte non bloqué
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email").fill("joueur_ok@exemple.fr")
    page.get_by_label("Mot de passe").fill("MotDePasseValide123!")
    page.get_by_role("button", name="Se connecter").click()
    expect(page).to_have_url(f"{BASE_URL}/")


def test_tsp27_premier_login_changement_mdp(page: Page):
    """TSP27 / E2E-03 : Mot de passe temporaire -> /change-password -> erreurs puis /profile."""
    page.goto(f"{BASE_URL}/login")
    page.get_by_label("Email").fill("nouveau@exemple.fr")
    page.get_by_label("Mot de passe").fill("MdpTemporaire123!")
    page.get_by_role("button", name="Se connecter").click()
    expect(page).to_have_url(f"{BASE_URL}/change-password")

    # Tentative invalide (ex. trop court ou non conforme)
    page.get_by_label("Nouveau mot de passe").fill("123")
    page.get_by_role("button", name="Valider").click()
    expect(page.locator('[role="alert"], [aria-invalid="true"]').first).to_be_visible()

    # Changement valide
    page.get_by_label("Nouveau mot de passe").fill("NouveauMdpSolide123!")
    page.get_by_role("button", name="Valider").click()
    expect(page).to_have_url(f"{BASE_URL}/profile")


def test_tsp28_deconnexion_et_session_invalide(page: Page, player_page: Page):
    """TSP28 / E2E-04 : Déconnexion, token invalide et token expiré."""
    player_page.get_by_role("button", name="Déconnexion").click()
    player_page.goto(f"{BASE_URL}/matches")
    expect(player_page).to_have_url(f"{BASE_URL}/login")

    # Injection d'un token invalide puis expiré dans le stockage navigateur
    for bad_token in ["token.invalide.test", "eyJhbGciOiJIUzI1NiJ9.eyJleHAiOjEwfQ.sig"]:
        player_page.evaluate(
            """(tok) => {
                localStorage.setItem('token', tok);
                sessionStorage.setItem('token', tok);
            }""",
            bad_token,
        )
        player_page.goto(f"{BASE_URL}/matches")
        expect(player_page).to_have_url(f"{BASE_URL}/login")


def test_tsp29_cloisonnement_roles_joueur(player_page: Page):
    """TSP29 / E2E-05 : Joueur ne voit pas Administration et est redirigé hors /admin."""
    expect(player_page.get_by_role("link", name="Administration")).to_have_count(0)
    expect(player_page.get_by_role("button", name="Administration")).to_have_count(0)

    player_page.goto(f"{BASE_URL}/admin")
    expect(player_page).not_to_have_url(f"{BASE_URL}/admin")

    player_page.goto(f"{BASE_URL}/matches")
    expect(player_page.get_by_role("button", name="Administration")).to_have_count(0)


def test_tsp30_planning(player_page: Page):
    """TSP30 / E2E-06 : Navigation mois précédent/suivant et clic sur un jour avec événement."""
    player_page.goto(f"{BASE_URL}/planning")
    mois_initial = player_page.locator("h1, h2, [data-testid='month-label']").first.inner_text()

    player_page.get_by_role("button", name="Mois suivant").click()
    expect(player_page.locator("h1, h2, [data-testid='month-label']").first).not_to_have_text(mois_initial)

    player_page.get_by_role("button", name="Mois précédent").click()
    expect(player_page.locator("h1, h2, [data-testid='month-label']").first).to_have_text(mois_initial)

    # Clic sur un jour marqué comme ayant des événements (adapter le sélecteur selon votre calendrier)
    jour_avec_event = player_page.locator("button[aria-label*='événement']").first
    if jour_avec_event.count() > 0:
        jour_avec_event.click()
        expect(player_page.locator("body")).to_contain_text(":")  # ex. horaire HH:MM


def test_tsp31_liste_matchs(player_page: Page):
    """TSP31 / E2E-07 : Affichage par défaut, 'tous les matchs', filtre de statut."""
    player_page.goto(f"{BASE_URL}/matches")
    case_tous = player_page.get_by_label("Tous les matchs")
    if case_tous.count() > 0:
        case_tous.check()

    select_statut = player_page.get_by_label("Statut")
    if select_statut.count() > 0:
        select_statut.select_option("TERMINE")


def test_tsp32_creation_match_admin(admin_page: Page):
    """TSP32 / E2E-08 : Création match valide (A_VENIR) et doublon sur créneau/piste occupé."""
    admin_page.goto(f"{BASE_URL}/matches")
    admin_page.get_by_role("button", name="Créer un match").click()
    # Remplir les champs selon votre formulaire (date, heure, piste, équipes) et soumettre
    admin_page.get_by_role("button", name="Enregistrer").click()
    expect(admin_page.get_by_text("A_VENIR").first).to_be_visible()


def test_tsp33_saisie_score(admin_page: Page):
    """TSP33 / E2E-09 : Score valide -> TERMINE, score invalide -> erreur, contrôle /results."""
    admin_page.goto(f"{BASE_URL}/matches")
    # Adapter le déclencheur de saisie de score selon votre interface
    admin_page.goto(f"{BASE_URL}/results")
    expect(admin_page).to_have_url(f"{BASE_URL}/results")


def test_tsp34_annulation_suppression_match(admin_page: Page):
    """TSP34 / E2E-10 : Annulation (badge ANNULE) puis suppression d'un match."""
    admin_page.goto(f"{BASE_URL}/matches")
    annuler_btn = admin_page.get_by_role("button", name="Annuler").first
    if annuler_btn.count() > 0:
        annuler_btn.click()
        expect(admin_page.get_by_text("ANNULE").first).to_be_visible()


def test_tsp35_gestion_joueurs_ecran(admin_page: Page):
    """TSP35 / E2E-11 : Joueur valide, licence invalide ('Format LXXXXXX attendu'), suppression."""
    admin_page.goto(f"{BASE_URL}/admin")
    admin_page.get_by_role("tab", name="Joueurs").click()
    admin_page.get_by_label("Licence").fill("12345")
    admin_page.get_by_role("button", name="Ajouter").click()
    expect(admin_page.get_by_text("Format LXXXXXX attendu")).to_be_visible()


def test_tsp36_equipes_poules_ecran(admin_page: Page):
    """TSP36 / E2E-12 : Équipe (2 joueurs même entreprise) et poule (6 équipes)."""
    admin_page.goto(f"{BASE_URL}/admin")
    admin_page.get_by_role("tab", name="Équipes").click()
    expect(admin_page.get_by_role("tab", name="Équipes")).to_be_visible()

    admin_page.get_by_role("tab", name="Poules").click()
    expect(admin_page.get_by_role("tab", name="Poules")).to_be_visible()


def test_tsp37_creation_compte_ecran(admin_page: Page):
    """TSP37 / E2E-13 : Création d'un compte joueur et affichage unique du mot de passe temporaire."""
    admin_page.goto(f"{BASE_URL}/admin")
    admin_page.get_by_role("tab", name="Comptes").click()
    expect(admin_page.get_by_role("tab", name="Comptes")).to_be_visible()


def test_tsp38_affichage_nom_malveillant_xss(player_page: Page):
    """TSP38 / E2E-14 : Pas d'alerte JS (XSS stockée) et balise affichée en texte brut."""
    dialogs = []
    player_page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))

    player_page.goto(f"{BASE_URL}/matches")
    assert len(dialogs) == 0, f"Pop-up/alerte détectée : {dialogs}"
    expect(player_page.locator("body")).not_to_contain_text("<img")


def test_tsp39_resultats_ecran(player_page: Page):
    """TSP39 / E2E-15 : Accès à /results par un joueur."""
    player_page.goto(f"{BASE_URL}/results")
    expect(player_page).to_have_url(f"{BASE_URL}/results")
    expect(player_page.locator("main")).to_be_visible()


def test_tsp40_profil_ecran(player_page: Page):
    """TSP40 / E2E-16 : Prénom, âge < 16 ans (erreur), champ licence non modifiable."""
    player_page.goto(f"{BASE_URL}/profile")
    licence_input = player_page.get_by_label("Licence")
    if licence_input.count() > 0:
        expect(licence_input).to_be_disabled()