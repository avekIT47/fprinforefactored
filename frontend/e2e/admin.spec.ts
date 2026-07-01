import { expect, test, type Page } from '@playwright/test';

const ADMIN_EMAIL = process.env.E2E_ADMIN_EMAIL ?? 'admin@fpr.local';
const ADMIN_PASSWORD = process.env.E2E_ADMIN_PASSWORD ?? 'change-me-admin-password';

const EDITOR_EMAIL = 'e2e-editor@fpr-e2e.ru';
const EDITOR_PASSWORD = 'editor-password-e2e-1';

async function loginAs(page: Page, email: string, password: string): Promise<void> {
  // чистим сессию: иначе при смене пользователя /admin/login редиректит на дашборд
  await page.context().clearCookies();
  await page.goto('/admin/login');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Пароль').fill(password);
  await page.getByRole('button', { name: 'Войти' }).click();
  // дождаться завершения входа и ухода со страницы логина (иначе goto гонкой вернёт на /login)
  await page.waitForURL(/\/admin\/(dashboard|regions|users|moderation)/, { timeout: 15_000 });
}

test.describe('Админка и роли', () => {
  test('аноним перенаправляется на логин', async ({ page }) => {
    await page.goto('/admin/dashboard');
    await expect(page).toHaveURL(/\/admin\/login/);
  });

  test('администратор входит и видит дашборд', async ({ page }) => {
    await loginAs(page, ADMIN_EMAIL, ADMIN_PASSWORD);
    await expect(page).toHaveURL(/\/admin\/dashboard/);
    await expect(page.getByText('Регионов всего')).toBeVisible();
    await expect(page.getByText('89')).toBeVisible();
  });

  test('администратор редактирует регион', async ({ page }) => {
    await loginAs(page, ADMIN_EMAIL, ADMIN_PASSWORD);
    await page.goto('/admin/regions?q=Тверская');
    await page.getByRole('link', { name: 'Тверская область' }).click();
    await expect(page.getByRole('heading', { name: /Тверская область/ })).toBeVisible();
    const nameInput = page.getByLabel('Официальное название');
    await nameInput.fill('Федерация пауэрлифтинга Тверской области');
    await page.getByRole('button', { name: 'Сохранить' }).first().click();
    await expect(page.getByText(/изменения сохранены/i)).toBeVisible();
  });

  test('администратор создаёт редактора с назначенным регионом', async ({ page }) => {
    await loginAs(page, ADMIN_EMAIL, ADMIN_PASSWORD);
    await page.goto('/admin/users');
    // идемпотентность: если уже создан прошлым прогоном — пропускаем создание
    const exists = await page.getByText(EDITOR_EMAIL).count();
    if (exists === 0) {
      await page.getByLabel('Email').fill(EDITOR_EMAIL);
      await page.getByLabel('ФИО').fill('E2E Редактор');
      await page.getByLabel('Пароль', { exact: true }).fill(EDITOR_PASSWORD);
      await page.getByLabel('Роль', { exact: true }).selectOption('region_editor');
      await page.getByRole('button', { name: 'Создать' }).click();
      await expect(page.getByText(EDITOR_EMAIL)).toBeVisible();
    }
    // назначаем регион Москва
    const userBlock = page.locator('div', { hasText: EDITOR_EMAIL }).last();
    await userBlock.getByLabel(/Назначенные регионы/).selectOption('RU-MOW');
    await userBlock.getByRole('button', { name: 'Сохранить' }).click();
  });

  test('редактор видит только свои регионы и не видит пользователей', async ({ page }) => {
    await loginAs(page, EDITOR_EMAIL, EDITOR_PASSWORD);
    await expect(page).toHaveURL(/\/admin\/dashboard/);
    // пункта «Пользователи» нет в навигации
    await expect(page.getByRole('link', { name: 'Пользователи' })).toHaveCount(0);
    // чужой регион недоступен
    await page.goto('/admin/regions?q=Тверская');
    await page.getByRole('link', { name: 'Тверская область' }).click();
    await expect(page.getByText(/нет доступа к этому региону/i)).toBeVisible();
  });

  test('правка редактора уходит на модерацию, модератор подтверждает', async ({ page }) => {
    const marker = `Описание E2E ${Date.now()}`;
    await loginAs(page, EDITOR_EMAIL, EDITOR_PASSWORD);
    await page.goto('/admin/regions?q=Москва');
    await page.getByRole('link', { name: 'Москва', exact: true }).click();
    await page.getByLabel('Описание').fill(marker);
    await page.getByRole('button', { name: 'Сохранить' }).first().click();
    await expect(page.getByText(/сохранены|модерацию/i)).toBeVisible();

    // модератор (админ имеет права модератора) одобряет
    await page.goto('/admin/login');
    await loginAs(page, ADMIN_EMAIL, ADMIN_PASSWORD);
    await page.goto('/admin/moderation');
    const card = page.locator('div', { hasText: marker }).last();
    await card.getByRole('button', { name: 'Одобрить' }).click();

    // изменение применилось на публичной странице
    await page.goto('/regions/moskva');
    await expect(page.getByText(marker)).toBeVisible();
  });
});
