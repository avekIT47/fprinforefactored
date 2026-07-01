# API

База: `/api/v1`. Интерактивная документация: `GET /api/docs` (Swagger UI),
схема — `GET /api/openapi.json`. Healthcheck: `GET /api/health`.

Пагинация везде единая: `?page=1&page_size=20` →
`{"items": [...], "total": N, "page": 1, "page_size": 20, "pages": K}`.

## Авторизация

JWT в httpOnly cookies (`fpr_access` 15 мин, `fpr_refresh` 30 дней,
SameSite=Lax). Мутирующие запросы требуют заголовок
`X-Requested-With: XMLHttpRequest` (CSRF-защита). Поддерживается и
`Authorization: Bearer` для машинных клиентов.

| Метод | Путь | Описание |
|-------|------|----------|
| POST | `/auth/login` | вход `{email, password}` → user + cookies (rate limit 5/мин) |
| POST | `/auth/refresh` | обновление access по refresh cookie |
| POST | `/auth/logout` | выход (очистка cookies) |
| GET | `/auth/me` | текущий пользователь |

## Публичные

| Метод | Путь | Описание |
|-------|------|----------|
| GET | `/regions/map` | 89 регионов для карты: code, slug, name, has_data, data_status, map_path_id |
| GET | `/regions?district=&q=&has_data=` | список регионов |
| GET | `/regions/{code_or_slug}` | детальная: отделение, контакты, ссылки, люди, соревнования, протоколы, документы, соседи по округу |
| GET | `/federations?district=&q=` | региональные федерации |
| GET | `/federations/{slug}` | отделение |
| GET | `/protocols?year=&region=&discipline=&q=` | протоколы |
| GET | `/protocols/years` | годы с количеством |
| GET | `/calendar?year=&region=&upcoming=` | соревнования |
| GET | `/documents?category=&q=` | документы |
| GET | `/news`, `/news/{slug}` | новости |
| GET | `/updates/latest` | последние обновления для главной |
| GET | `/search?q=&type=&page=` | поиск (см. SEARCH.md), rate limit 30/мин |
| GET | `/search/suggest?q=` | подсказки |
| POST | `/feedback` | «Сообщить об ошибке» → очередь модерации (5/мин) |
| GET | `/files/{id}`, `/files/{id}/download` | метаданные/скачивание файла |
| GET | `/sitemap.xml`, `/robots.txt` | SEO (вне префикса /api) |

### Пример: регион

```bash
curl http://localhost:8080/api/v1/regions/moskva
```

```json
{
  "code": "RU-MOW", "slug": "moskva", "name": "Москва",
  "federal_district": "Центральный", "data_status": "needs_review",
  "branch": {
    "official_name": "…", "logo_url": "/storage/fpr-files/logo/…",
    "contacts": [...], "links": [...], "people": [...]
  },
  "upcoming_competitions": [...], "latest_protocols": [...],
  "district_neighbours": [{"slug": "moskovskaya-oblast", "name": "Московская область"}]
}
```

## Админские (роль в скобках)

| Метод | Путь | Доступ |
|-------|------|--------|
| GET | `/admin/dashboard` | staff |
| GET/PATCH | `/admin/regions`, `/admin/regions/{id}` | staff; editor — только свои регионы |
| PATCH | `/admin/branches/{id}` | staff (editor → модерация при MODERATION_REQUIRED) |
| POST/DELETE | `/admin/branches/{id}/contacts`, `/admin/contacts/{id}` | staff |
| POST/PATCH/DELETE | `/admin/branches/{id}/links`, `/admin/links/{id}` | staff |
| POST/DELETE | `/admin/branches/{id}/people`, `/admin/people/{id}` | staff |
| POST | `/admin/branches/{id}/logo` | staff; multipart, PNG/JPG/WebP/SVG ≤5 МБ |
| GET/POST/DELETE | `/admin/protocols` (+`/file`, `/reindex`) | staff |
| GET/POST/DELETE | `/admin/calendar` | staff |
| GET/POST/DELETE | `/admin/documents` (+`/file`) | staff |
| GET/POST | `/admin/users`, PATCH `/admin/users/{id}` | administrator |
| GET/POST | `/admin/moderation`, `/admin/moderation/{id}/resolve` | moderator, administrator |
| GET | `/admin/audit-log?q=` | administrator |
| POST | `/imports/run` `{source}` | administrator (rate limit 5/мин) |
| GET | `/imports/runs`, `/imports/conflicts?status=` | administrator |
| POST | `/imports/conflicts/{id}/resolve` `{action: accept\|reject\|merge, merged_value?}` | administrator |

Ошибки: `{"detail": "сообщение"}`; 401 — не авторизован, 403 — нет прав/CSRF,
404 — не найдено, 409 — конфликт, 413 — большой файл, 429 — rate limit,
503 — недоступно файловое хранилище.
