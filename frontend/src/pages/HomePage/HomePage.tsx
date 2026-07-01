import React, { useCallback, useMemo } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { newsApi } from '@/entities/news/api/newsApi';
import type { RegionMapItem } from '@/entities/region/model/types';
import { RussiaMap } from '@/widgets/RussiaMap/RussiaMap';
import { RegionSidePanel } from '@/widgets/RegionSidePanel/RegionSidePanel';
import { SearchBar } from '@/widgets/SearchBar/SearchBar';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { formatDate } from '@/shared/lib/format';
import { usePageMeta, JsonLd } from '@/shared/lib/seo';
import styles from './HomePage.module.css';

const QUICK_LINKS = [
  { to: '/federations', title: 'Федерации', text: 'Региональные отделения ФПР по всей России' },
  { to: '/calendar', title: 'Календарь', text: 'Всероссийские и региональные соревнования' },
  { to: '/protocols', title: 'Протоколы', text: 'Результаты соревнований по годам' },
  { to: '/documents', title: 'Документы', text: 'Положения, регламенты и правила' },
  { to: '/documents?category=antidoping', title: 'Антидопинг', text: 'РУСАДА, списки и образование' },
  { to: '/documents?category=normativy', title: 'Нормативы', text: 'Разрядные нормативы ЕВСК' },
];

const UPDATE_KIND_LABEL: Record<string, string> = {
  protocol: 'Протокол',
  competition: 'Соревнование',
  news: 'Новость',
  region: 'Регион',
};

export const HomePage: React.FC = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedCode = searchParams.get('region');

  usePageMeta({
    title: 'ФПР — Федерация пауэрлифтинга России: регионы, календарь, протоколы',
    description:
      'Официальный сайт Федерации пауэрлифтинга России. Интерактивная карта региональных отделений, календарь соревнований, протоколы и документы.',
    canonicalPath: '/',
  });

  const mapQuery = useQuery({ queryKey: ['regions', 'map'], queryFn: regionsApi.getMap });
  const updatesQuery = useQuery({
    queryKey: ['updates', 'latest'],
    queryFn: newsApi.getLatestUpdates,
    staleTime: 60_000,
  });

  const handleSelect = useCallback(
    (region: RegionMapItem) => {
      setSearchParams({ region: region.code }, { replace: false });
    },
    [setSearchParams],
  );

  const closePanel = useCallback(() => {
    setSearchParams({}, { replace: true });
  }, [setSearchParams]);

  const regionsWithData = useMemo(
    () => mapQuery.data?.filter((r) => r.has_data).length ?? 0,
    [mapQuery.data],
  );

  return (
    <div>
      <JsonLd
        data={{
          '@context': 'https://schema.org',
          '@type': 'SportsOrganization',
          name: 'Федерация пауэрлифтинга России',
          alternateName: 'ФПР',
          url: typeof window !== 'undefined' ? window.location.origin : '',
          sport: 'Powerlifting',
        }}
      />

      <section className={styles.hero}>
        <div className="container">
          <p className={styles.eyebrow}>Официальный сайт</p>
          <h1 className={styles.title}>Федерация пауэрлифтинга России</h1>
          <p className={styles.lead}>
            Региональные отделения на карте страны, календарь соревнований, протоколы и
            документы — в одном месте.
          </p>
          <div className={styles.heroSearch}>
            <SearchBar large placeholder="Найти регион, федерацию или протокол…" />
          </div>

          <div className={styles.barbell} aria-hidden="true">
            <span className={styles.plateGroup}>
              <i className={styles.collar} />
              <i className={`${styles.plate} ${styles.p15}`} />
              <i className={`${styles.plate} ${styles.p20}`} />
              <i className={`${styles.plate} ${styles.p25}`} />
            </span>
            <span className={styles.bar} />
            <span className={styles.plateGroup}>
              <i className={`${styles.plate} ${styles.p25}`} />
              <i className={`${styles.plate} ${styles.p20}`} />
              <i className={`${styles.plate} ${styles.p15}`} />
              <i className={styles.collar} />
            </span>
          </div>

          <dl className={styles.scoreboard}>
            <div className={styles.stat}>
              <span className={styles.statValue}>{mapQuery.data?.length ?? 89}</span>
              <dt className={styles.statLabel}>субъектов на карте</dt>
            </div>
            <div className={styles.stat}>
              <span className={styles.statValue}>{regionsWithData || '—'}</span>
              <dt className={styles.statLabel}>отделений с данными</dt>
            </div>
            <div className={styles.stat}>
              <span className={styles.statValue}>8</span>
              <dt className={styles.statLabel}>федеральных округов</dt>
            </div>
          </dl>
        </div>
      </section>

      <section className={`container ${styles.mapSection}`} aria-label="Карта регионов">
        <div className={styles.mapFrame}>
          <div className={styles.mapHead}>
            <h2 className={styles.mapHeadTitle}>Региональные отделения</h2>
            <span className={styles.mapHeadHint}>Выберите регион на карте</span>
          </div>
          <div className={styles.mapInner}>
            {mapQuery.isLoading && <Spinner label="Загружаем карту…" />}
            {mapQuery.isError && (
              <div className={styles.mapFallback}>
                <p>Карта временно недоступна.</p>
                <Link to="/regions">Открыть список регионов</Link>
              </div>
            )}
            {mapQuery.data && (
              <RussiaMap
                regions={mapQuery.data}
                selectedCode={selectedCode}
                onSelect={handleSelect}
              />
            )}
            {selectedCode && <RegionSidePanel regionCode={selectedCode} onClose={closePanel} />}
          </div>
        </div>
        <p className={styles.mapHint}>
          Нет нужного региона на карте? Откройте <Link to="/regions">полный список регионов</Link>.
        </p>
      </section>

      <section className="container" aria-label="Разделы сайта">
        <h2 className={styles.sectionTitle}>Разделы</h2>
        <div className={styles.quickGrid}>
          {QUICK_LINKS.map((link) => (
            <Link key={link.to + link.title} to={link.to} className={styles.quickLink}>
              <Card className={styles.quickCard}>
                <h3>{link.title}</h3>
                <p>{link.text}</p>
              </Card>
            </Link>
          ))}
        </div>
      </section>

      <section className="container" aria-label="Последние обновления">
        <h2 className={styles.sectionTitle}>Последние обновления</h2>
        {updatesQuery.data && updatesQuery.data.length > 0 ? (
          <Card padded={false}>
            <ul className={styles.updates}>
              {updatesQuery.data.map((u, i) => (
                <li key={`${u.url}-${i}`} className={styles.updateRow}>
                  <span className={styles.updateKind}>{UPDATE_KIND_LABEL[u.kind] ?? u.kind}</span>
                  {u.url.startsWith('http') ? (
                    <a href={u.url} target="_blank" rel="noopener noreferrer">{u.title}</a>
                  ) : (
                    <Link to={u.url}>{u.title}</Link>
                  )}
                  <span className={styles.updateDate}>{formatDate(u.date)}</span>
                </li>
              ))}
            </ul>
          </Card>
        ) : (
          <p className={styles.noUpdates}>Обновления появятся после публикации данных.</p>
        )}
      </section>
    </div>
  );
};

export default HomePage;
