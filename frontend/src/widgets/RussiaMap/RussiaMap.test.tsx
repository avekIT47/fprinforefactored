import { fireEvent, render, screen } from '@testing-library/react';
import { RussiaMap } from './RussiaMap';
import { REGION_PATHS } from './mapPaths';
import type { RegionMapItem } from '@/entities/region/model/types';

const regions: RegionMapItem[] = [
  {
    code: 'RU-MOW',
    slug: 'moskva',
    name: 'Москва',
    federal_district: 'Центральный',
    has_data: true,
    data_status: 'confirmed',
    map_path_id: 'RU-MOW',
  },
  {
    code: 'RU-SPE',
    slug: 'sankt-peterburg',
    name: 'Санкт-Петербург',
    federal_district: 'Северо-Западный',
    has_data: false,
    data_status: 'missing',
    map_path_id: 'RU-SPE',
  },
];

describe('RussiaMap', () => {
  it('содержит 85 path-регионов из легаси-карты', () => {
    expect(REGION_PATHS).toHaveLength(85);
    expect(REGION_PATHS.map((p) => p.code)).toContain('RU-KAM');
  });

  it('рендерит регионы с aria-метками', () => {
    render(<RussiaMap regions={regions} selectedCode={null} onSelect={() => {}} />);
    expect(screen.getByLabelText('Москва')).toBeInTheDocument();
    expect(
      screen.getByLabelText('Санкт-Петербург — информация уточняется'),
    ).toBeInTheDocument();
  });

  it('вызывает onSelect по клику на регион', () => {
    const onSelect = vi.fn();
    render(<RussiaMap regions={regions} selectedCode={null} onSelect={onSelect} />);
    fireEvent.click(screen.getByLabelText('Москва'));
    expect(onSelect).toHaveBeenCalledWith(expect.objectContaining({ code: 'RU-MOW' }));
  });

  it('выбирает регион с клавиатуры (Enter)', () => {
    const onSelect = vi.fn();
    render(<RussiaMap regions={regions} selectedCode={null} onSelect={onSelect} />);
    fireEvent.keyDown(screen.getByLabelText('Москва'), { key: 'Enter' });
    expect(onSelect).toHaveBeenCalledTimes(1);
  });

  it('помечает выбранный регион aria-pressed', () => {
    render(<RussiaMap regions={regions} selectedCode="RU-MOW" onSelect={() => {}} />);
    expect(screen.getByLabelText('Москва')).toHaveAttribute('aria-pressed', 'true');
  });
});
