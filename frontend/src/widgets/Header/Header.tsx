import React, { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { SearchBar } from '@/widgets/SearchBar/SearchBar';
import styles from './Header.module.css';

const NAV_ITEMS = [
  { to: '/regions', label: 'Регионы' },
  { to: '/federations', label: 'Федерации' },
  { to: '/calendar', label: 'Календарь' },
  { to: '/protocols', label: 'Протоколы' },
  { to: '/documents', label: 'Документы' },
];

export const Header: React.FC = () => {
  const [menuOpen, setMenuOpen] = useState(false);

  return (
    <header className={styles.header}>
      <div className={`container ${styles.inner}`}>
        <Link to="/" className={styles.brand} aria-label="ФПР — на главную">
          <img
            src="/fpr-logo.webp"
            alt="Эмблема Федерации пауэрлифтинга России"
            width={44}
            height={44}
            className={styles.emblem}
          />
          <span className={styles.brandText}>
            <strong>ФПР</strong>
            <small>Федерация пауэрлифтинга России</small>
          </span>
        </Link>

        <nav className={`${styles.nav} ${menuOpen ? styles.navOpen : ''}`} aria-label="Основная навигация">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => (isActive ? `${styles.link} ${styles.linkActive}` : styles.link)}
              onClick={() => setMenuOpen(false)}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className={styles.search}>
          <SearchBar />
        </div>

        <button
          type="button"
          className={styles.burger}
          aria-label={menuOpen ? 'Закрыть меню' : 'Открыть меню'}
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen((v) => !v)}
        >
          <span />
          <span />
          <span />
        </button>
      </div>
      <div className="ribbon" aria-hidden="true" />
    </header>
  );
};

export default Header;
