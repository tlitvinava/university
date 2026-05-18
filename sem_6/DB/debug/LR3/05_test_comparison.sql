-- Тестирование процедур сравнения схем
-- Запуск всех тестов для лабораторной работы №3

SET SERVEROUTPUT ON SIZE UNLIMITED

PROMPT ========================================
PROMPT ТЕСТИРОВАНИЕ ЛАБОРАТОРНОЙ РАБОТЫ №3
PROMPT ========================================
PROMPT

-- Подключение от имени DEV для создания тестовых данных
-- Сначала выполняем 01_create_users_and_schemas.sql

PROMPT Создаем тестовые данные в DEV...
-- Тестовые данные уже созданы в 01_create_users_and_schemas.sql
-- Добавим еще одну таблицу с циклической зависимостью для тестирования

-- Подключаемся как DEV
-- CONNECT dev/dev123

-- Создаем таблицу с циклической ссылкой для теста (если нужно)
-- CREATE TABLE parent (
--     id NUMBER PRIMARY KEY,
--     name VARCHAR2(100),
--     child_id NUMBER REFERENCES child(id)
-- );
-- 
-- CREATE TABLE child (
--     id NUMBER PRIMARY KEY,
--     name VARCHAR2(100),
--     parent_id NUMBER REFERENCES parent(id)
-- );

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 1: Проверка циклических зависимостей в DEV
PROMPT ========================================
PROMPT

DECLARE
    v_result VARCHAR2(4000);
BEGIN
    v_result := schema_compare.check_circular_refs('DEV');
    DBMS_OUTPUT.PUT_LINE('Результат: ' || v_result);
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 2: Получение порядка создания таблиц
PROMPT ========================================
PROMPT

DECLARE
    v_order sys.odcivarchar2list;
BEGIN
    v_order := schema_compare.get_creation_order('DEV');
    DBMS_OUTPUT.PUT_LINE('Порядок создания таблиц в схеме DEV:');
    FOR i IN 1..v_order.COUNT LOOP
        DBMS_OUTPUT.PUT_LINE(i || '. ' || v_order(i));
    END LOOP;
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 3: Сравнение таблиц между DEV и PROD
PROMPT ========================================
PROMPT

BEGIN
    schema_compare.compare_schemas('DEV', 'PROD', 'TABLE');
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 4: Полное сравнение всех объектов
PROMPT ========================================
PROMPT

BEGIN
    schema_compare_v2.compare_all_objects('DEV', 'PROD');
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 5: Генерация скрипта обновления
PROMPT ========================================
PROMPT

DECLARE
    v_script CLOB;
BEGIN
    v_script := schema_compare_final.generate_update_script('DEV', 'PROD');
    DBMS_OUTPUT.PUT_LINE('=== СКРИПТ ОБНОВЛЕНИЯ ===');
    DBMS_OUTPUT.PUT_LINE(v_script);
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 6: Генерация скрипта удаления
PROMPT ========================================
PROMPT

DECLARE
    v_script CLOB;
BEGIN
    v_script := schema_compare_final.generate_drop_script('DEV', 'PROD');
    DBMS_OUTPUT.PUT_LINE('=== СКРИПТ УДАЛЕНИЯ ===');
    DBMS_OUTPUT.PUT_LINE(v_script);
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 7: Генерация полного скрипта миграции
PROMPT ========================================
PROMPT

DECLARE
    v_script CLOB;
BEGIN
    v_script := schema_compare_final.generate_migration_script('DEV', 'PROD', TRUE);
    DBMS_OUTPUT.PUT_LINE('=== ПОЛНЫЙ СКРИПТ МИГРАЦИИ ===');
    DBMS_OUTPUT.PUT_LINE(v_script);
END;
/

PROMPT 
PROMPT ========================================
PROMPT ТЕСТ 8: Полный отчет
PROMPT ========================================
PROMPT

BEGIN
    schema_compare_final.generate_full_report('DEV', 'PROD');
END;
/

PROMPT 
PROMPT ========================================
PROMPT ВСЕ ТЕСТЫ ЗАВЕРШЕНЫ
PROMPT ========================================
