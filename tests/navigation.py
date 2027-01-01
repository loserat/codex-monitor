"""Navigate through the visible UI. Primary pages must always be one click away."""
def navigate(page, title):
    nav = page.locator('.rail nav:visible, .dock:visible')
    if page.locator('.dock').is_visible() and title not in ('Übersicht','Live','Topologien','Limits und Resets','Hermes','MCP-Nutzung'):
        page.get_by_role('button', name='Menü', exact=True).click()
        nav = page.locator('dialog nav')
    nav.get_by_role('button', name=title, exact=True).click()


def login(page, password):
    """Stop before a failed login can leak field values into UI assertion reports."""
    page.locator('[name=password]').fill(password)
    with page.expect_response(lambda r: r.url.endswith('/api/login')) as response:
        page.locator('[type=submit]').click()
    if not response.value.ok:
        page.locator('[name=password]').fill('')
        raise RuntimeError(f'Anmeldung fehlgeschlagen (HTTP {response.value.status})')


def login_snapshot(page, password, *keys):
    """Read only the fields needed by the test before Chromium evicts the response."""
    result = []
    def capture(route):
        response = route.fetch(timeout=40000)
        if response.ok:
            payload = response.json()
            for key in keys:
                payload = payload[key]
            result.append(payload)
        route.fulfill(response=response)
        response.dispose()

    # The login form appears only after the anonymous data request has completed.
    page.locator('[name=password]').wait_for(timeout=30000)
    page.route('**/api/data*', capture, times=1)
    with page.expect_response(lambda r: '/api/data' in r.url and r.status == 200, timeout=45000):
        login(page, password)
    return result[0]
