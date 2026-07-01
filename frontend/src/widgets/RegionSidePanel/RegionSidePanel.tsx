import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { regionsApi } from '@/entities/region/api/regionsApi';
import { api } from '@/shared/api/client';
import { Button } from '@/shared/ui/Button/Button';
import { Spinner } from '@/shared/ui/Spinner/Spinner';
import { ErrorState } from '@/shared/ui/ErrorState/ErrorState';
import { StatusChip } from '@/shared/ui/StatusChip/StatusChip';
import { formatDate, formatDateRange, linkKindLabel } from '@/shared/lib/format';
import styles from './RegionSidePanel.module.css';

interface RegionSidePanelProps {
  regionCode: string;
  onClose: () => void;
}

const FALLBACK_LOGO = '/fpr-logo.webp';

export const RegionSidePanel: React.FC<RegionSidePanelProps> = ({ regionCode, onClose }) => {
  const panelRef = useRef<HTMLElement>(null);
  const [reportSent, setReportSent] = useState(false);
  const [reportOpen, setReportOpen] = useState(false);
  const [reportText, setReportText] = useState('');

  const { data, isLoading, isError, refetch } = useQuery({
    queryKey: ['region', regionCode],
    queryFn: () => regionsApi.getOne(regionCode),
  });

  useEffect(() => {
    setReportSent(false);
    setReportOpen(false);
    setReportText('');
    panelRef.current?.focus();
  }, [regionCode]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const sendReport = useCallback(async () => {
    await api.post('/feedback', { region_code: regionCode, message: reportText });
    setReportSent(true);
    setReportOpen(false);
  }, [regionCode, reportText]);

  const branch = data?.branch ?? null;
  const websites = branch?.links.filter((l) => l.kind === 'website') ?? [];
  const socials = branch?.links.filter((l) => l.kind !== 'website') ?? [];
  const emails = branch?.contacts.filter((c) => c.kind === 'email') ?? [];
  const phones = branch?.contacts.filter((c) => c.kind === 'phone') ?? [];
  const addresses = branch?.contacts.filter((c) => c.kind === 'address') ?? [];
  const leader = branch?.people.find((p) => p.role.toLowerCase().includes('руковод') || p.role.toLowerCase().includes('президент')) ?? branch?.people[0];
  const hasContactInfo =
    websites.length > 0 ||
    socials.length > 0 ||
    emails.length > 0 ||
    phones.length > 0 ||
    addresses.length > 0 ||
    Boolean(leader);

  return (
    <aside
      ref={panelRef}
      className={styles.panel}
      role="dialog"
      aria-label={data ? `Регион: ${data.name}` : 'Информация о регионе'}
      tabIndex={-1}
    >
      <button type="button" className={styles.close} onClick={onClose} aria-label="Закрыть панель">
        ×
      </button>

      {isLoading && <Spinner label="Загружаем данные региона…" />}
      {isError && <ErrorState onRetry={() => refetch()} />}

      {data && (
        <div className={styles.content}>
          <header className={styles.header}>
            <img
              src={branch?.logo_thumb_url ?? branch?.logo_url ?? FALLBACK_LOGO}
              alt={branch ? `Логотип: ${branch.official_name}` : 'Логотип ФПР'}
              className={styles.logo}
              loading="lazy"
              onError={(e) => {
                (e.currentTarget as HTMLImageElement).src = FALLBACK_LOGO;
              }}
            />
            <div>
              <h2 className={styles.title}>{data.name}</h2>
              {branch?.official_name && <p className={styles.subtitle}>{branch.official_name}</p>}
              <StatusChip status={data.data_status} />
            </div>
          </header>

          <p className={styles.metaLine}>{data.federal_district} федеральный округ</p>

          {!data.has_data && (
            <p className={styles.note}>
              Информация по региону уточняется. Если вы представляете региональное отделение —
              свяжитесь с нами через форму обратной связи.
            </p>
          )}

          {data.has_data && !hasContactInfo && (
            <p className={styles.note}>
              Контакты и сайты отделения пока не заполнены. Ниже доступны протоколы и календарь
              региона, а также полная страница.
            </p>
          )}

          {(websites.length > 0 || socials.length > 0) && (
            <section className={styles.section}>
              <h3 className={styles.sectionTitle}>Сайты и соцсети</h3>
              <ul className={styles.list}>
                {websites.map((link) => (
                  <li key={link.id}>
                    <a href={link.url} target="_blank" rel="noopener noreferrer">
                      {link.title ?? link.url}
                    </a>
                    {link.is_primary && <span className={styles.primaryMark}>основной</span>}
                    {link.is_stale && <span className={styles.staleMark}>возможно неактуален</span>}
                  </li>
                ))}
                {socials.map((link) => (
                  <li key={link.id}>
                    <a href={link.url} target="_blank" rel="noopener noreferrer">
                      {linkKindLabel(link.kind)}
                      {link.title ? ` — ${link.title}` : ''}
                    </a>
                    {link.is_stale && <span className={styles.staleMark}>возможно неактуален</span>}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {(emails.length > 0 || phones.length > 0 || leader || addresses.length > 0) && (
            <section className={styles.section}>
              <h3 className={styles.sectionTitle}>Контакты</h3>
              <ul className={styles.list}>
                {leader && (
                  <li>
                    <span className={styles.muted}>{leader.role}: </span>
                    {leader.full_name}
                  </li>
                )}
                {emails.map((c) => (
                  <li key={c.id}>
                    <a href={`mailto:${c.value}`}>{c.value}</a>
                  </li>
                ))}
                {phones.map((c) => (
                  <li key={c.id}>
                    <a href={`tel:${c.value.replace(/[^+\d]/g, '')}`}>{c.value}</a>
                  </li>
                ))}
                {addresses.map((c) => (
                  <li key={c.id}>{c.value}</li>
                ))}
              </ul>
            </section>
          )}

          {data.upcoming_competitions.length > 0 && (
            <section className={styles.section}>
              <h3 className={styles.sectionTitle}>Ближайшие соревнования</h3>
              <ul className={styles.list}>
                {data.upcoming_competitions.slice(0, 3).map((c) => (
                  <li key={c.id}>
                    <span className={styles.muted}>{formatDateRange(c.starts_on, c.ends_on)} — </span>
                    {c.title}
                  </li>
                ))}
              </ul>
            </section>
          )}

          {data.latest_protocols.length > 0 && (
            <section className={styles.section}>
              <h3 className={styles.sectionTitle}>Последние протоколы</h3>
              <ul className={styles.list}>
                {data.latest_protocols.slice(0, 3).map((p) => {
                  const href = p.file_url ?? p.external_url;
                  return (
                    <li key={p.id}>
                      {href ? (
                        <a href={href} target="_blank" rel="noopener noreferrer">
                          {p.title}
                        </a>
                      ) : (
                        p.title
                      )}
                      <span className={styles.muted}> · {p.year}</span>
                    </li>
                  );
                })}
              </ul>
            </section>
          )}

          <section className={styles.section}>
            <h3 className={styles.sectionTitle}>Разделы региона</h3>
            <div className={styles.chips}>
              <Link to={`/protocols?region=${data.slug}`} className={styles.chip}>
                Протоколы
                {data.latest_protocols.length > 0 ? ` · ${data.latest_protocols.length}` : ''}
              </Link>
              <Link to={`/calendar?region=${data.slug}`} className={styles.chip}>
                Календарь
                {data.upcoming_competitions.length > 0
                  ? ` · ${data.upcoming_competitions.length}`
                  : ''}
              </Link>
              {data.documents.length > 0 && (
                <Link to={`/regions/${data.slug}`} className={styles.chip}>
                  Документы · {data.documents.length}
                </Link>
              )}
            </div>
          </section>

          {branch?.last_verified_at && (
            <p className={styles.verified}>Данные проверены: {formatDate(branch.last_verified_at)}</p>
          )}

          <div className={styles.actions}>
            <Link to={`/regions/${data.slug}`} className={styles.openLink}>
              <Button>Открыть страницу региона</Button>
            </Link>
            {reportSent ? (
              <p className={styles.reportThanks}>Спасибо! Сообщение отправлено модераторам.</p>
            ) : reportOpen ? (
              <div className={styles.reportForm}>
                <textarea
                  className={styles.reportInput}
                  value={reportText}
                  onChange={(e) => setReportText(e.target.value)}
                  placeholder="Что не так с данными региона?"
                  rows={3}
                />
                <div className={styles.reportButtons}>
                  <Button size="sm" onClick={sendReport} disabled={reportText.trim().length < 5}>
                    Отправить
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => setReportOpen(false)}>
                    Отмена
                  </Button>
                </div>
              </div>
            ) : (
              <Button variant="ghost" onClick={() => setReportOpen(true)}>
                Сообщить об ошибке
              </Button>
            )}
          </div>
        </div>
      )}
    </aside>
  );
};

export default RegionSidePanel;
