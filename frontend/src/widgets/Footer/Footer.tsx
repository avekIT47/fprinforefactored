import React from 'react';
import { Link } from 'react-router-dom';
import { FEDERAL_DISTRICTS } from '@/entities/region/model/types';
import styles from './Footer.module.css';

export const Footer: React.FC = () => (
  <footer className={styles.footer}>
    <div className="ribbon" aria-hidden="true" />
    <div className={`container ${styles.inner}`}>
      <div className={styles.col}>
        <h3 className={styles.colTitle}>Федерация</h3>
        <Link to="/about" className={styles.link}>О федерации</Link>
        <Link to="/contacts" className={styles.link}>Контакты</Link>
        <Link to="/news" className={styles.link}>Новости</Link>
      </div>
      <div className={styles.col}>
        <h3 className={styles.colTitle}>Спортсменам</h3>
        <Link to="/calendar" className={styles.link}>Календарь соревнований</Link>
        <Link to="/protocols" className={styles.link}>Протоколы</Link>
        <Link to="/documents" className={styles.link}>Документы</Link>
        <Link to="/documents?category=antidoping" className={styles.link}>Антидопинг</Link>
        <Link to="/documents?category=normativy" className={styles.link}>Нормативы</Link>
      </div>
      <div className={styles.col}>
        <h3 className={styles.colTitle}>Регионы</h3>
        {FEDERAL_DISTRICTS.map((district) => (
          <Link
            key={district}
            to={`/regions?district=${encodeURIComponent(district)}`}
            className={styles.link}
          >
            {district} ФО
          </Link>
        ))}
      </div>
    </div>
    <div className={`container ${styles.bottom}`}>
      <p>© {new Date().getFullYear()} Федерация пауэрлифтинга России</p>
      <a href="/sitemap.xml" className={styles.link}>Карта сайта</a>
    </div>
  </footer>
);

export default Footer;
