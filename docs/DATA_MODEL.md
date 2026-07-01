# Модель данных

PostgreSQL 16, расширения `pg_trgm` и `unaccent`. Все PK — UUID,
у большинства таблиц `created_at`/`updated_at` (timezone-aware).

## ERD (основные связи)

```mermaid
erDiagram
    regions ||--o| federation_branches : "1:1"
    federation_branches ||--o{ branch_contacts : has
    federation_branches ||--o{ branch_links : has
    federation_branches ||--o{ branch_people : has
    federation_branches ||--o{ branch_logos : history
    federation_branches }o--o| files : logo_file
    regions ||--o{ competitions : hosts
    regions ||--o{ protocols : scoped
    regions ||--o{ documents : scoped
    competitions ||--o{ protocols : results
    protocols }o--o| files : file
    documents }o--o| files : file
    users }o--o{ roles : user_roles
    users ||--o{ region_assignments : edits
    regions ||--o{ region_assignments : assigned
    import_runs ||--o{ import_items : produces
    import_runs ||--o{ import_conflicts : produces
    import_runs ||--o{ import_sources : snapshots
    import_sources }o--o| files : snapshot
    users ||--o{ audit_logs : acted
    users ||--o{ moderation_queue : authored
```

## Таблицы

### Справочник и отделения

| Таблица | Назначение | Ключевые поля |
|---------|-----------|----------------|
| `regions` | 89 субъектов РФ | `code` (RU-MOW, уник.), `slug` (уник.), `name`, `type` (city/oblast/republic/krai/autonomous_okrug/autonomous_oblast), `federal_district`, `map_path_id` (id path в SVG, NULL у 4 новых регионов), `has_data`, `data_status` (confirmed/needs_review/missing) |
| `federation_branches` | региональное отделение (1:1 с регионом) | `region_id`, `slug`, `official_name`, `short_name`, `description`, `logo_file_id`, `status` (active/inactive/unknown), `data_status`, `source_url`, `last_verified_at` |
| `branch_contacts` | контакты | `kind` (email/phone/address/other), `value`, `label`, `is_primary`, `source` (manual/import) |
| `branch_links` | сайты/соцсети | `kind` (website/vk/telegram/youtube/other), `url`, `is_primary`, `is_stale` (возможно неактуален — не удаляем) |
| `branch_people` | руководители | `full_name`, `role`, `email`, `phone`, `source` |
| `branch_logos` | история логотипов | `file_id`, `is_current`; актуальный продублирован в `branches.logo_file_id` |

### Контент

| Таблица | Ключевые поля |
|---------|----------------|
| `competitions` | `title`, `starts_on`/`ends_on`, `city`, `level`, `discipline`, `region_id?`, `source_url`, `data_status` |
| `protocols` | `title`, `year`, `discipline`, `competition_type`, `region_id?`, `competition_id?`, `file_id?` **или** `external_url`, `parsed_text` (извлечённый текст), `text_index_status` (pending/indexed/failed/skipped), `data_status` |
| `documents` | `title`, `category` (polozhenie/normativy/antidoping/charter/other), `file_id?`/`external_url`, `published_on`, `parsed_text` |
| `news` | `slug`, `title`, `excerpt`, `body`, `published_at`, `is_published` |

### Файлы

`files`: `bucket`, `key` (уник.), `filename`, `content_type`, `size`, `sha256`
(дедупликация), `kind` (logo/protocol/document/snapshot), `thumb_key` (превью
логотипа 128×128 PNG). Публичный URL: `{PUBLIC_STORAGE_URL}/{key}` через nginx → MinIO.

### Импорт

| Таблица | Назначение |
|---------|-----------|
| `import_runs` | прогон: `source`, `status`, `stats` (new/unchanged/conflicts/errors JSONB), `error`, `triggered_by` |
| `import_sources` | снапшоты страниц: `url`, `encoding`, `status_code`, `snapshot_file_id` |
| `import_items` | разобранные сущности: `entity_type`, `status` (new/unchanged/conflict/error/applied), `payload` JSONB, `raw_fragment` (нераспознанные куски не теряются) |
| `import_conflicts` | расхождения: `entity_label`, `field`, `current_value`, `new_value`, `source_url`, `status` (open/accepted/rejected/merged), `resolved_by/at` |

### Доступ и аудит

| Таблица | Назначение |
|---------|-----------|
| `users`, `roles`, `user_roles` | пользователи и роли (administrator/region_editor/moderator), пароли — argon2id |
| `region_assignments` | назначение регионов редакторам |
| `audit_logs` | все действия админки: `user_email`, `action`, `entity_type/id`, `payload` JSONB |
| `moderation_queue` | правки редакторов (при `MODERATION_REQUIRED=true`) и обратная связь посетителей |

### Поиск

`search_documents`: денормализованный индекс (`entity_type`+`entity_id` уник.),
`title`, `title_norm`, `subtitle`, `url`, `search_text` (нормализованный текст +
транслитерация + алиасы), `ts` — **generated column**
`to_tsvector('russian', search_text)`.

Индексы: GIN(`ts`), GIN(`title_norm` gin_trgm_ops), GIN(`search_text` gin_trgm_ops).

## Правила целостности данных

1. Статус `confirmed` ставится только человеком; парсер никогда не перезаписывает
   confirmed-данные — создаёт `import_conflicts`.
2. Новые данные парсера применяются со статусом `needs_review`.
3. Регион считается `has_data`, как только у отделения появляется логотип,
   контакт или ссылка.
4. Файлы не удаляются физически при удалении сущности (FK `SET NULL`).
