# Лабораторная работа №3 - Сравнение схем БД

## Запуск Oracle

```bash
cd sem_6/DB/LR3
docker-compose up -d
```

**Параметры подключения в DataGrip:**
- Host: `localhost`
- Port: `1522`
- SID: `ORCL`
- Username: `system`
- Password: `oracle`

## Порядок выполнения скриптов

1. **01_create_users_and_schemas.sql** - создание пользователей DEV и PROD, тестовых данных
2. **02_schema_compare_tables.sql** - пакет для сравнения таблиц
3. **03_compare_procedures_functions_indexes.sql** - пакет для сравнения процедур/функций/индексов
4. **04_full_migration_script.sql** - пакет для генерации DDL скриптов
5. **05_test_comparison.sql** - тесты

## Тестирование

```sql
-- Полный отчет
SET SERVEROUTPUT ON SIZE UNLIMITED
EXEC schema_compare_final.generate_full_report('DEV', 'PROD');

-- Скрипт обновления
SELECT schema_compare_final.generate_update_script('DEV', 'PROD') FROM dual;

-- Скрипт удаления
SELECT schema_compare_final.generate_drop_script('DEV', 'PROD') FROM dual;

-- Полный скрипт миграции
SELECT schema_compare_final.generate_migration_script('DEV', 'PROD') FROM dual;
```

## Остановка

```bash
docker-compose down
```
