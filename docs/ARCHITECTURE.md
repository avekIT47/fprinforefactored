# Архитектура сайта ФПР

Официальный сайт Федерации пауэрлифтинга России. Центральный сценарий: пользователь
открывает главную страницу, видит интерактивную SVG-карту России, кликает регион —
открывается боковая панель регионального отделения, из которой доступна полная
страница региона.

## 1. Компоненты системы

```mermaid
graph TD
    subgraph Browser
        SPA[React SPA - Vite build]
    end
    subgraph Docker Compose
        NGINX[nginx: статика SPA + reverse proxy]
        API[FastAPI backend]
        PG[(PostgreSQL 16<br/>pg_trgm + unaccent)]
        S3[(MinIO<br/>S3-compatible storage)]
    end
    EXT[fpr-info.ru<br/>источник импорта]

    SPA -->|/api/v1/*| NGINX
    NGINX --> API
    NGINX -->|/storage/*| S3
    API --> PG
    API --> S3
    API -->|httpx, rate-limited| EXT
```

| Слой | Технология | Назначение |
|------|-----------|------------|
| Frontend | React 18 + TypeScript + Vite, TanStack Query, React Router, CSS Modules | SPA: публичные страницы + админка |
| Backend | FastAPI, SQLAlchemy 2 (async), Pydantic v2, Alembic | REST API `/api/v1`, авторизация, импорт, поиск, SEO-эндпоинты |
| База | PostgreSQL 16 + `pg_trgm` + `unaccent` | данные + full-text/fuzzy поиск |
| Файлы | MinIO (S3 API) | логотипы, протоколы, документы, снапшоты импорта |
| Прокси | nginx | отдача SPA, проксирование API, кеширование статики |

Монорепозиторий: текущий корень проекта. Исходные данные (`data/logo_refactored`,
`svg-map-Russia-master`) не изменяются — читаются seed-скриптами и конвертером карты.

```text
FPR_info_refactored/
  frontend/            React + TS (FSD-структура: app/pages/widgets/features/entities/shared)
  backend/             FastAPI (app/api, core, db, models, schemas, services, parsers, search, auth, admin, storage, seed)
  docker/              nginx, postgres init
  data/                исходные логотипы, seed, imports (не трогаем оригиналы)
  svg-map-Russia-master/  исходная карта (read-only источник)
  docs/                документация
  docker-compose.yml   prod-запуск одной командой
  docker-compose.dev.yml
```

## 2. Иерархия страниц

```text
Главная (/)                                  карта + поиск + быстрые ссылки
├── Регионы (/regions)                       список всех 89 субъектов + карта-fallback
│   └── Регион (/regions/:slug)              напр. /regions/moskva
├── Федерации (/federations)                 региональные отделения ФПР
│   └── Отделение (/federations/:slug)
├── Календарь (/calendar)                    соревнования, фильтр по году/региону
├── Протоколы (/protocols)
│   └── Протоколы за год (/protocols/:year)  напр. /protocols/2025
├── Документы (/documents)                   положения, нормативы, антидопинг
├── Новости (/news)
│   └── Новость (/news/:slug)
├── Поиск (/search?q=...)
├── О федерации (/about)
├── Контакты (/contacts)
└── Админка (/admin)                         закрыта авторизацией, noindex
    ├── /admin/login
    ├── /admin/dashboard
    ├── /admin/regions, /admin/regions/:id
    ├── /admin/federations
    ├── /admin/protocols
    ├── /admin/calendar
    ├── /admin/documents
    ├── /admin/imports
    ├── /admin/users
    └── /admin/audit-log
```

Глубина — максимум 2 уровня от главной (правило трёх кликов выполняется:
главная → карта/список → страница региона).

## 3. URL-схема

| Страница | URL | Родитель | Навигация | Приоритет |
|----------|-----|----------|-----------|-----------|
| Главная | `/` | — | логотип | high |
| Список регионов | `/regions` | `/` | header | high |
| Регион | `/regions/:slug` | `/regions` | карта, список, поиск | high |
| Федерации | `/federations` | `/` | header | medium |
| Отделение | `/federations/:slug` | `/federations` | список | medium |
| Календарь | `/calendar` | `/` | header | high |
| Протоколы | `/protocols`, `/protocols/:year` | `/` | header | high |
| Документы | `/documents` | `/` | header | medium |
| Новости | `/news`, `/news/:slug` | `/` | footer | low |
| Поиск | `/search?q=` | `/` | строка поиска в header | high |
| О федерации | `/about` | `/` | footer | low |
| Контакты | `/contacts` | `/` | footer | low |

Правила: латинские slug в нижнем регистре через дефис (`sankt-peterburg`,
`evreyskaya-avtonomnaya-oblast`), без дат и ID в URL, состояние выбранного
региона на главной — query-параметр `/?region=RU-MOW` (не создаёт дублей,
закрыт canonical на `/`).

## 4. Навигация

**Header** (5 пунктов + поиск): Регионы · Федерации · Календарь · Протоколы ·
Документы; справа — строка поиска. Логотип ФПР → `/`.

**Footer**: 
- «Федерация»: О федерации, Контакты, Новости;
- «Спортсменам»: Календарь, Протоколы, Документы, Антидопинг (`/documents?category=antidoping`), Нормативы (`/documents?category=normativy`);
- «Регионы»: 8 федеральных округов → `/regions?district=...`;
- служебное: политика, sitemap.

**Хлебные крошки** повторяют URL: `Главная > Регионы > Москва`,
`Главная > Протоколы > 2025`. Размечаются JSON-LD `BreadcrumbList`.

**Боковая панель региона** — навигационный хаб: из неё ссылки на страницу
региона, сайт федерации, соцсети, последние протоколы и ближайшие соревнования.

## 5. Внутренние ссылки

Hub-and-spoke: страница региона — хаб; спицы — протоколы региона
(`/protocols?region=`), события календаря (`/calendar?region=`), отделение
федерации (`/federations/:slug`). Каждый протокол/событие ссылается обратно на
регион. Соседние регионы того же федерального округа перелинкованы блоком
«Регионы округа» — сирот среди 89 региональных страниц нет даже без данных.
Якорные тексты — названия регионов и федераций, не «подробнее».

## 6. Backend-модули

```text
app/
  core/        конфиг (.env), безопасность, логирование structlog
  db/          сессии, base, инициализация
  models/      SQLAlchemy: users/roles, regions, federation_branches, contacts,
               links, people, logos, competitions, protocols, documents, news,
               files, import_*, search_documents, audit_logs, moderation_queue
  schemas/     Pydantic v2
  api/v1/      auth, regions, federations, contacts, links, protocols, calendar,
               documents, news, search, imports, admin, files, seo (sitemap/robots)
  auth/        JWT (httpOnly cookies), роли, зависимости доступа
  services/    бизнес-логика, audit, moderation
  parsers/     fpr-info.ru: httpx + selectolax, rate limit, снапшоты
  search/      нормализация, aliases, tsvector + pg_trgm, ранжирование
  storage/     MinIO/S3 клиент, валидация файлов, thumbnails
  seed/        regions (89 субъектов), logos (data/logo_refactored), admin user
```

## 7. Потоки данных

1. **Карта**: SPA получает `/api/v1/regions/map` (код, slug, имя, статус данных)
   и накладывает на собственный SVG-компонент; клик → `/api/v1/regions/{code}` →
   панель.
2. **Импорт**: админ запускает `POST /api/v1/imports/run` → парсер скачивает
   страницы fpr-info.ru → снапшоты в MinIO → import_items → сопоставление с
   текущими данными → конфликты в очередь → админ принимает/отклоняет →
   только после этого пишется в боевые таблицы + audit_log.
3. **Поиск**: индексатор собирает search_documents из всех сущностей →
   tsvector + trigram; запрос нормализуется (ё→е, lower, translit, aliases) →
   объединение точных и fuzzy-результатов → ранжирование.
4. **Файлы**: загрузка через API (валидация типа/размера) → MinIO → метаданные
   в `files`; PDF/XLSX → извлечение текста → индексация.

## 8. Безопасность

JWT access (15 мин) + refresh (30 дней) в httpOnly Secure SameSite=Lax cookies;
CSRF-защита: проверка заголовка `X-Requested-With` на мутирующих методах +
SameSite. Пароли — argon2. Роли: administrator / region_editor / moderator,
региональные назначения через region_assignments. Rate limiting на
login/search/imports. Валидация загрузок: whitelist MIME/расширений, лимит
размера, запрет исполняемых файлов. Все админ-действия — в audit_logs.
