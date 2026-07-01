import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { searchApi } from '@/entities/search/api/searchApi';
import styles from './SearchBar.module.css';

interface SearchBarProps {
  placeholder?: string;
  large?: boolean;
  initialValue?: string;
}

export const SearchBar: React.FC<SearchBarProps> = ({
  placeholder = 'Регион, федерация, протокол…',
  large = false,
  initialValue = '',
}) => {
  const navigate = useNavigate();
  const [value, setValue] = useState(initialValue);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [open, setOpen] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const wrapRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const onClickOutside = (event: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener('mousedown', onClickOutside);
    return () => document.removeEventListener('mousedown', onClickOutside);
  }, []);

  useEffect(() => {
    if (value.trim().length < 2) {
      setSuggestions([]);
      return;
    }
    const timer = setTimeout(async () => {
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;
      try {
        const data = await searchApi.suggest(value.trim(), controller.signal);
        setSuggestions(data.suggestions);
        setOpen(data.suggestions.length > 0);
      } catch {
        /* подсказки не критичны */
      }
    }, 200);
    return () => clearTimeout(timer);
  }, [value]);

  const submit = useCallback(
    (query: string) => {
      const q = query.trim();
      if (!q) return;
      setOpen(false);
      navigate(`/search?q=${encodeURIComponent(q)}`);
    },
    [navigate],
  );

  return (
    <div className={`${styles.wrap} ${large ? styles.large : ''}`} ref={wrapRef}>
      <form
        role="search"
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          submit(value);
        }}
      >
        <input
          type="search"
          className={styles.input}
          value={value}
          placeholder={placeholder}
          aria-label="Поиск по сайту"
          onChange={(event) => setValue(event.target.value)}
          onFocus={() => suggestions.length > 0 && setOpen(true)}
        />
        <button type="submit" className={styles.submit} aria-label="Найти">
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2" />
            <path d="m20 20-4-4" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
        </button>
      </form>
      {open && (
        <ul className={styles.suggestions} role="listbox">
          {suggestions.map((s) => (
            <li key={s}>
              <button type="button" className={styles.suggestion} onClick={() => submit(s)}>
                {s}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default SearchBar;
