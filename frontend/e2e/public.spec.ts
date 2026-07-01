import { expect, test } from '@playwright/test';

test.describe('Публичная часть', () => {
  test('главная: карта России и быстрые ссылки', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/ФПР/);
    await expect(page.getByRole('heading', { name: /Федерация пауэрлифтинга России/ })).toBeVisible();
    // карта: 85 интерактивных path-регионов
    const map = page.getByRole('group', { name: /карта регионов/i });
    await expect(map).toBeVisible();
    await expect(map.locator('path[data-region]')).toHaveCount(89);
    await expect(page.getByRole('link', { name: 'Протоколы', exact: true }).first()).toBeVisible();
  });

  test('клик по региону открывает боковую панель', async ({ page }) => {
    await page.goto('/');
    await page.locator('path[data-region="RU-MOW"]').click({ force: true });
    const panel = page.getByRole('dialog', { name: /Регион: Москва/ });
    await expect(panel).toBeVisible();
    await expect(panel.getByRole('heading', { name: 'Москва' })).toBeVisible();
    // URL обновился без перезагрузки
    await expect(page).toHaveURL(/region=RU-MOW/);
  });

  test('из панели открывается страница региона', async ({ page }) => {
    await page.goto('/?region=RU-MOW');
    await page.getByRole('button', { name: 'Открыть страницу региона' }).click();
    await expect(page).toHaveURL(/\/regions\/moskva/);
    await expect(page.getByRole('heading', { level: 1, name: 'Москва' })).toBeVisible();
    // хлебные крошки
    await expect(page.getByLabel('Хлебные крошки')).toContainText('Регионы');
  });

  test('поиск находит регион с опечаткой', async ({ page }) => {
    await page.goto('/search?q=камачатка');
    await expect(page.getByRole('link', { name: /Камчатский край/ }).first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test('поиск по сокращению: мск -> Москва', async ({ page }) => {
    await page.goto('/search?q=мск');
    await expect(page.getByRole('link', { name: /^Москва/ }).first()).toBeVisible({
      timeout: 15_000,
    });
  });

  test('список регионов с фильтром по округу', async ({ page }) => {
    await page.goto('/regions?district=Уральский');
    await expect(page.getByRole('link', { name: /Свердловская область/ })).toBeVisible();
    await expect(page.getByRole('link', { name: /Москва$/ })).toHaveCount(0);
  });

  test('страница региона без данных показывает «информация уточняется»', async ({ page }) => {
    await page.goto('/regions/chukotskiy-ao');
    await expect(page.getByText(/информация по региону уточняется/i)).toBeVisible();
  });

  test('sitemap и robots отдаются', async ({ request }) => {
    const sitemap = await request.get('/sitemap.xml');
    expect(sitemap.ok()).toBeTruthy();
    expect(await sitemap.text()).toContain('/regions/moskva');
    const robots = await request.get('/robots.txt');
    expect(await robots.text()).toContain('Disallow: /admin');
  });
});
