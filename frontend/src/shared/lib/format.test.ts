import { formatBytes, formatDate, formatDateRange, linkKindLabel } from './format';

describe('format utils', () => {
  it('formatDate выводит русскую дату', () => {
    expect(formatDate('2025-02-15')).toMatch(/15\s+февраля\s+2025/);
  });

  it('formatDate выдерживает мусор', () => {
    expect(formatDate(null)).toBe('—');
    expect(formatDate('not-a-date')).toBe('—');
  });

  it('formatDateRange сворачивает одинаковые даты', () => {
    expect(formatDateRange('2025-02-15', '2025-02-15')).not.toContain('—');
    expect(formatDateRange('2025-02-15', '2025-02-18')).toContain('—');
  });

  it('formatBytes', () => {
    expect(formatBytes(512)).toBe('512 Б');
    expect(formatBytes(2048)).toBe('2.0 КБ');
  });

  it('linkKindLabel известные и неизвестные типы', () => {
    expect(linkKindLabel('vk')).toBe('ВКонтакте');
    expect(linkKindLabel('unknown-kind')).toBe('Ссылка');
  });
});
