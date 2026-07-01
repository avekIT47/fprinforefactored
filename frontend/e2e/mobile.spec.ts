import { expect, test } from '@playwright/test';

test.describe('Мобильная версия', () => {
  test('карта масштабируется, панель региона открывается снизу', async ({ page }) => {
    await page.goto('/');
    const map = page.getByRole('group', { name: /карта регионов/i });
    await expect(map).toBeVisible();
    const box = await map.boundingBox();
    expect(box?.width).toBeLessThanOrEqual(page.viewportSize()!.width);

    await page.locator('path[data-region="RU-MOW"]').click({ force: true });
    const panel = page.getByRole('dialog', { name: /Регион: Москва/ });
    await expect(panel).toBeVisible();
    // bottom sheet: панель прижата к низу экрана
    const panelBox = await panel.boundingBox();
    const viewport = page.viewportSize()!;
    expect(panelBox!.y + panelBox!.height).toBeGreaterThan(viewport.height - 8);
  });

  test('бургер-меню открывает навигацию', async ({ page }) => {
    await page.goto('/');
    await page.getByRole('button', { name: 'Открыть меню' }).click();
    await expect(page.getByRole('link', { name: 'Календарь' }).first()).toBeVisible();
  });
});
