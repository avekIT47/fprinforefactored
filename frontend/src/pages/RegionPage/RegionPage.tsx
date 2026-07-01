import React from 'react';
import { Link, useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { Breadcrumbs } from '@/shared/ui/Breadcrumbs/Breadcrumbs';
import { Card } from '@/shared/ui/Card/Card';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { EmptyState } from '@/shared/ui/EmptyState/EmptyState';
import { StatusChip } from '@/shared/ui/StatusChip/StatusChip';
import { usePageMeta, JsonLd } from '@/shared/lib/seo';
import { formatDate, formatDateRange, linkKindLabel } from '@/shared/lib/format';
import { ApiError } from '@/shared/api/client';
import styles from './RegionPage.module.css';

const FALLBACK_LOGO = '/fpr-logo.webp';

export const RegionPage: React.FC = () => {
  const { slug = '' } = useParams();
  const { data, isLoading, isError, error, refetch } = useQuery({
    queryKey: ['region', slug],
    queryFn: () => regionsApi.getOne(slug),
    enabled: Boolean(slug),
  });

  usePageMeta({
    title: data
      ? `Федерация пауэрлифтинга — ${data.name}: контакты, сайт, протоколы`
      : 'Регион | ФПР',
    description: data
      ? `Региональное отделение ФПР: ${data.name}. ${
          data.branch?.official_name ?? 'Отделение Федерации пауэрлифтинга России'
        } — контакты, официальный сайт, календарь соревнований и протоколы.`
      : undefined,
    canonicalPath: data ? `/regions/${data.slug}` : undefined,
  });

  if (isLoading) return <div className="container"><Spinner /></div>;
  if (isError) {
    const notFound = error instanceof ApiError && error.status === 404;
    return (
      <div className="container">
        <ErrorState
          title={notFound ? 'Регион не найден' : 'Не удалось загрузить регион'}
          message={notFound ? 'Проверьте адрес или выберите регион из списка.' : undefined}
          onRetry={notFound ? undefined : () => refetch()}
        />
      </div>
    );
  }
  if (!data) return null;

  const branch = data.branch;
  const websites = branch?.links.filter((l) => l.kind === 'website') ?? [];
  const socials = branch?.links.filter((l) => l.kind !== 'website') ?? [];

  return (
    <div className="container">
      <Breadcrumbs items={[{ label: 'Регионы', to: '/regions' }, { label: data.name }]} />

      <JsonLd
        data={{
          '@context': 'https://schema.org',
          '@type': 'SportsOrganization',
          name: branch?.official_name ?? `Региональное отделение ФПР — ${data.name}`,
          sport: 'Powerlifting',
          parentOrganization: { '@type': 'SportsOrganization', name: 'Федерация пауэрлифтинга России' },
          address: { '@type': 'PostalAddress', addressRegion: data.name, addressCountry: 'RU' },
          ...(websites[0] ? { url: websites[0].url } : {}),
        }}
      />

      <header className={styles.header}>
        <img
          src={branch?.logo_url ?? FALLBACK_LOGO}
          alt={branch ? `Логотип: ${branch.official_name}` : 'Логотип ФПР'}
          className={styles.logo}
          onError={(e) => {
            (e.currentTarget as HTMLImageElement).src = FALLBACK_LOGO;
          }}
        />
        <div className={styles.headerText}>
          <p className={styles.district}>{data.federal_district} федеральный округ</p>
          <h1 className={styles.title}>{data.name}</h1>
          {branch && <p className={styles.branchName}>{branch.official_name}</p>}
          <div className={styles.statusRow}>
            <StatusChip status={data.data_status} />
            <span className={styles.updated}>Данные обновлены: {formatDate(data.updated_at)}</span>
          </div>
        </div>
      </header>

      {!data.has_data && (
        <Card className={styles.noDataCard}>
          <p>
            Информация по региону уточняется. Если вы представляете региональное отделение,
            напишите нам через страницу <Link to="/contacts">контактов</Link>.
          </p>
        </Card>
      )}

      <div className={styles.grid}>
        <div className={styles.main}>
          {branch?.description && (
            <Card>
              <h2>О региональном отделении</h2>
              <p className={styles.description}>{branch.description}</p>
            </Card>
          )}

          <Card>
            <h2>Календарь соревнований</h2>
            {data.upcoming_competitions.length > 0 ? (
              <table>
                <thead>
                  <tr>
                    <th>Даты</th>
                    <th>Соревнование</th>
                    <th>Город</th>
                  </tr>
                </thead>
                <tbody>
                  {data.upcoming_competitions.map((c) => (
                    <tr key={c.id}>
                      <td>{formatDateRange(c.starts_on, c.ends_on)}</td>
                      <td>{c.title}</td>
                      <td>{c.city ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            ) : (
              <EmptyState title="Соревнования не запланированы" hint="Следите за общероссийским календарём.">
                <Link to="/calendar">Открыть календарь ФПР</Link>
              </EmptyState>
            )}
          </Card>

          <Card>
            <h2>Протоколы региона</h2>
            {data.latest_protocols.length > 0 ? (
              <>
                <ul className={styles.protocolList}>
                  {data.latest_protocols.map((p) => {
                    const href = p.file_url ?? p.external_url;
                    return (
                      <li key={p.id}>
                        {href ? (
                          <a href={href} target="_blank" rel="noopener noreferrer">{p.title}</a>
                        ) : (
                          p.title
                        )}
                        <span className={styles.protocolMeta}>
                          {p.year}
                          {p.discipline ? ` · ${p.discipline}` : ''}
                        </span>
                      </li>
                    );
                  })}
                </ul>
                <Link to={`/protocols?region=${data.slug}`}>Все протоколы региона →</Link>
              </>
            ) : (
              <EmptyState title="Протоколы пока не загружены">
                <Link to="/protocols">Все протоколы ФПР</Link>
              </EmptyState>
            )}
          </Card>

          {data.documents.length > 0 && (
            <Card>
              <h2>Документы</h2>
              <ul className={styles.protocolList}>
                {data.documents.map((d) => {
                  const href = d.file_url ?? d.external_url;
                  return (
                    <li key={d.id}>
                      {href ? (
                        <a href={href} target="_blank" rel="noopener noreferrer">{d.title}</a>
                      ) : (
                        d.title
                      )}
                    </li>
                  );
                })}
              </ul>
            </Card>
          )}
        </div>

        <aside className={styles.sidebar}>
          <Card>
            <h2>Контакты</h2>
            {branch && branch.people.length > 0 && (
              <div className={styles.contactBlock}>
                {branch.people.map((p) => (
                  <p key={p.id} className={styles.person}>
                    <strong>{p.full_name}</strong>
                    <span>{p.role}</span>
                    {p.email && <a href={`mailto:${p.email}`}>{p.email}</a>}
                    {p.phone && <a href={`tel:${p.phone.replace(/[^+\d]/g, '')}`}>{p.phone}</a>}
                  </p>
                ))}
              </div>
            )}
            {branch && branch.contacts.length > 0 ? (
              <ul className={styles.contactList}>
                {branch.contacts.map((c) => (
                  <li key={c.id}>
                    {c.kind === 'email' && <a href={`mailto:${c.value}`}>{c.value}</a>}
                    {c.kind === 'phone' && (
                      <a href={`tel:${c.value.replace(/[^+\d]/g, '')}`}>{c.value}</a>
                    )}
                    {(c.kind === 'address' || c.kind === 'other') && <span>{c.value}</span>}
                    {c.label && <span className={styles.contactLabel}> — {c.label}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              !branch?.people.length && <p className={styles.mutedText}>Контактные данные уточняются.</p>
            )}
          </Card>

          {(websites.length > 0 || socials.length > 0) && (
            <Card>
              <h2>Сайты и соцсети</h2>
              <ul className={styles.contactList}>
                {websites.map((l) => (
                  <li key={l.id}>
                    <a href={l.url} target="_blank" rel="noopener noreferrer">
                      {l.title ?? l.url}
                    </a>
                    {l.is_primary && <span className={styles.primaryMark}>основной</span>}
                    {l.is_stale && <span className={styles.staleMark}>возможно неактуален</span>}
                  </li>
                ))}
                {socials.map((l) => (
                  <li key={l.id}>
                    <a href={l.url} target="_blank" rel="noopener noreferrer">
                      {linkKindLabel(l.kind)}
                      {l.title ? ` — ${l.title}` : ''}
                    </a>
                  </li>
                ))}
              </ul>
            </Card>
          )}

          {data.district_neighbours.length > 0 && (
            <Card>
              <h2>Регионы округа</h2>
              <ul className={styles.contactList}>
                {data.district_neighbours.map((n) => (
                  <li key={n.slug}>
                    <Link to={`/regions/${n.slug}`}>{n.name}</Link>
                  </li>
                ))}
              </ul>
            </Card>
          )}
        </aside>
      </div>
    </div>
  );
};

export default RegionPage;
